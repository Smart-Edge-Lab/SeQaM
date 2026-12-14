#!/usr/bin/env bash
# SeQaM one-step installer: installs the whole platform on Ubuntu machines.
# Run it on the machine that shall become the SeQaM central host. See INSTALL.md for details.
#
# Usage: ./install.sh [options]
#   --host IP          address of this machine that the devices can reach (default: the source address of
#                      the default route)
#   --scenario FILE    copy FILE to the configuration directory as ScenarioConfig.json before installing
#   --ssh-user USER    user for ssh to the device hosts (default: the current user)
#   --skip-signoz      do not install or start SigNoz (use DATABASE_ENDPOINT/OTLP_URL from the env file)
#   --build            build all images from this source tree instead of pulling the published ones
#   --skip-build       neither pull nor build the images (they must exist already)
#   --skip-devices     install only this machine, not the devices of ScenarioConfig.json
#   -h, --help         show this help
#
# Environment: FOUNDRY_VERSION (SigNoz installer, default v0.5.0), SIGNOZ_DIR (default ~/signoz),
#              SEQAM_ENV_FILE (default env), SEQAM_IMAGE_NAMESPACE (registry and namespace of the images,
#              default smartedgefhdo, i.e. https://hub.docker.com/u/smartedgefhdo).

set -euo pipefail

REPO_DIR=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
FOUNDRY_VERSION=${FOUNDRY_VERSION:-v0.5.0}
SIGNOZ_DIR=${SIGNOZ_DIR:-$HOME/signoz}
# Names that SigNoz's Docker Compose deployment (made by Foundry) uses.
SIGNOZ_NETWORK=signoz-network
SIGNOZ_CLICKHOUSE=signoz-telemetrystore-clickhouse-0-0
SEQAM_IMAGE_NAMESPACE=${SEQAM_IMAGE_NAMESPACE:-smartedgefhdo}
export SEQAM_ENV_FILE=${SEQAM_ENV_FILE:-env}
SSH_OPTS=(-o BatchMode=yes -o StrictHostKeyChecking=accept-new -o ConnectTimeout=15)

HOST_IP=''
SCENARIO=''
SSH_USER=${USER:-$(id -un)}
SKIP_SIGNOZ=false
BUILD=false
SKIP_BUILD=false
SKIP_DEVICES=false

log() { printf '\033[1;34m==>\033[0m %s\n' "$*"; }
warn() { printf '\033[1;33mwarning:\033[0m %s\n' "$*" >&2; }
die() { printf '\033[1;31merror:\033[0m %s\n' "$*" >&2; exit 1; }

usage() { sed -n '2,19p' "${BASH_SOURCE[0]}" | sed 's/^# \{0,1\}//'; }

# Installs Docker and the tools the scripts need. Also sent to the device hosts over ssh, so it shall
# not use anything else from this file.
install_docker() {
  local packages=(docker.io docker-compose-v2 gettext-base curl ca-certificates "$@")
  local missing=()
  for p in "${packages[@]}"; do
    dpkg-query -W -f='${Status}' "$p" 2>/dev/null | grep -q 'install ok installed' || missing+=("$p")
  done
  if [ ${#missing[@]} -gt 0 ]; then
    command -v apt-get >/dev/null || { echo "only apt based systems (Ubuntu, Debian) are supported" >&2; return 1; }
    echo "installing ${missing[*]}"
    sudo apt-get update -qq
    sudo DEBIAN_FRONTEND=noninteractive NEEDRESTART_MODE=a apt-get install -y -qq "${missing[@]}" >/dev/null
  fi
  sudo systemctl enable --now docker >/dev/null 2>&1 || true
  id -nG "$(id -un)" | grep -qw docker || sudo usermod -aG docker "$(id -un)"
}

parse_args() {
  while [ $# -gt 0 ]; do
    case "$1" in
      --host) HOST_IP=$2; shift 2 ;;
      --scenario) SCENARIO=$(realpath "$2"); shift 2 ;;
      --ssh-user) SSH_USER=$2; shift 2 ;;
      --skip-signoz) SKIP_SIGNOZ=true; shift ;;
      --build) BUILD=true; shift ;;
      --skip-build) SKIP_BUILD=true; shift ;;
      --skip-devices) SKIP_DEVICES=true; shift ;;
      -h|--help) usage; exit 0 ;;
      *) usage; die "unknown option $1" ;;
    esac
  done
  [ -z "$SCENARIO" ] || [ -f "$SCENARIO" ] || die "no such file: $SCENARIO"
}

# Docker must be usable without sudo, because the build and generator scripts call it directly.
ensure_docker_access() {
  docker info >/dev/null 2>&1 && return
  if [ -z "${SEQAM_INSTALL_REEXEC:-}" ] && id -nG "$(id -un)" | grep -qw docker; then
    log "re-running with the new docker group membership"
    export SEQAM_INSTALL_REEXEC=1
    exec sg docker -c "$(printf '%q ' "$REPO_DIR/install.sh" "$@")"
  fi
  die "cannot talk to Docker; log out and in again (docker group) and re-run"
}

default_host_ip() {
  ip route get 1.1.1.1 2>/dev/null | awk '{for (i = 1; i < NF; i++) if ($i == "src") {print $(i + 1); exit}}'
}

config_path() {
  # shellcheck source=api/bin/install.config.sh
  (cd "$REPO_DIR/api/bin" && . ./install.config.sh && echo "$SEQAM_CONFIG_PATH")
}

# Sets KEY=VALUE in the env file, replacing an existing assignment.
set_env() {
  local file=$1 key=$2 value=$3
  if grep -qE "^${key}=" "$file"; then
    sed -i -E "s|^${key}=.*|${key}=${value}|" "$file"
  else
    printf '%s=%s\n' "$key" "$value" >> "$file"
  fi
}

# Installs SigNoz the official way: with SigNoz's Foundry tool (https://github.com/SigNoz/foundry) as a
# Docker Compose deployment.
install_signoz() {
  local foundryctl=$HOME/.local/bin/foundryctl
  if [ ! -x "$foundryctl" ]; then
    log "installing SigNoz Foundry $FOUNDRY_VERSION"
    curl -fsSL https://signoz.io/foundry.sh \
      | FOUNDRY_VERSION=$FOUNDRY_VERSION FOUNDRY_INSTALL_DIR=$HOME/.local/bin bash
  fi
  mkdir -p "$SIGNOZ_DIR"
  [ -f "$SIGNOZ_DIR/casting.yaml" ] || cat > "$SIGNOZ_DIR/casting.yaml" <<EOF
apiVersion: v1alpha1
kind: Installation
metadata:
  name: signoz
spec:
  deployment:
    flavor: compose
    mode: docker
EOF
  log "starting SigNoz (configuration in $SIGNOZ_DIR/casting.yaml)"
  (cd "$SIGNOZ_DIR" && "$foundryctl" cast -f casting.yaml --no-ledger --no-updater --format text) \
    || die "SigNoz did not start; see 'docker compose ps' in $SIGNOZ_DIR/pours/deployment"
}

configure() {
  local config
  config=$(config_path)
  log "installing the configuration into $config"
  "$REPO_DIR/api/bin/install.sh" >/dev/null
  local env_file=$config/$SEQAM_ENV_FILE
  [ -f "$env_file" ] || die "no env file $env_file"
  cp "$env_file" "$env_file.bak"
  set_env "$env_file" SEQAM_CENTRAL_HOST "$HOST_IP"
  set_env "$env_file" CLUSTER_HOST "$HOST_IP"
  set_env "$env_file" API_HOST "$HOST_IP"
  grep -qE '^API_PORT=' "$env_file" || set_env "$env_file" API_PORT 8000
  set_env "$env_file" PRIVATE_DOCKER_REGISTRY "$SEQAM_IMAGE_NAMESPACE"
  if [ "$SKIP_SIGNOZ" = false ]; then
    set_env "$env_file" DATABASE_ENDPOINT "$SIGNOZ_CLICKHOUSE"
    set_env "$env_file" OTLP_URL "$HOST_IP:4317"
  fi
  if [ -n "$SCENARIO" ]; then
    cp "$SCENARIO" "$config/ScenarioConfig.json"
  fi
}

# Loads the variables of api/bin/config.sh (image names, VERSION, API_HOST, ...) into this shell.
load_config() {
  set +u
  # shellcheck source=api/bin/config.sh
  cd "$REPO_DIR/api/bin" && . ./config.sh >/dev/null && cd "$REPO_DIR"
  set -u
}

build_images() {
  log "building the SeQaM images $VERSION (this takes a while)"
  "$REPO_DIR/api/bin/fast-build.sh" --local
}

# The SeQaM images of this version, as api/bin/fast-build.sh names them.
seqam_images() {
  printf '%s\n' "$EDPAPI_IMAGE_NAME" "$SEQAM_DISTRIBUTED_EVENT_MANAGER_IMAGE_NAME" \
    "$SEQAM_NETWORK_EVENT_MANAGER_IMAGE_NAME" "$SEQAM_NET_SPY_IMAGE_NAME" "$SEQAM_DOCKER_COMPOSE_GENERATOR"
  local app
  for app in small_benchmarking_client small_benchmarking_pod local_resource_fetcher; do
    echo "$PRIVATE_DOCKER_REGISTRY/${app}_fh_dortmund_project_emulate:$VERSION"
  done
}

# Pulls the published images of this version; builds them from source if one is not published (for
# example on a commit without a release tag) or if --build is given.
get_images() {
  if [ "$BUILD" = false ]; then
    log "pulling the SeQaM images $VERSION from $PRIVATE_DOCKER_REGISTRY"
    local image
    for image in $(seqam_images); do
      docker image inspect "$image" >/dev/null 2>&1 && continue
      if ! docker pull -q "$image" >/dev/null 2>&1; then
        warn "$image is not published; building the images from source instead"
        build_images
        return
      fi
    done
    return
  fi
  build_images
}

start_central() {
  log "generating the compose files"
  "$REPO_DIR/bare-composes/generate-docker-composes.sh" --skip-build >/dev/null
  local central=$REPO_DIR/bare-composes/seqam-central
  if docker network inspect "$SIGNOZ_NETWORK" >/dev/null 2>&1; then
    # Lets the API and Grafana reach ClickHouse as signoz-clickhouse.
    cat > "$central/docker-compose.override.yaml" <<EOF
services:
  edpapi:
    networks: [default, signoz]
  grafana:
    networks: [default, signoz]
networks:
  signoz:
    name: $SIGNOZ_NETWORK
    external: true
EOF
  fi
  log "starting the SeQaM central stack"
  (cd "$central" && docker compose up -d --quiet-pull)
}

# Prints "device_type device_name host" for every device of ScenarioConfig.json.
list_devices() {
  local config
  config=$(config_path)
  # The env file is sourced in a subshell, so that its variables can be used in ScenarioConfig.json.
  (set -a; . "$config/$SEQAM_ENV_FILE"; set +a; python3 - "$config/ScenarioConfig.json") <<'EOF'
import json, os, re, sys
with open(sys.argv[1]) as f:
    scenario = json.load(f)

def resolve(value):
    """Resolves the '$VARIABLE | default' syntax of the configuration files."""
    match = re.fullmatch(r'\s*\$(\w+)\s*(?:\|\s*(.*?))?\s*', value or '')
    if not match:
        return value or ''
    return os.environ.get(match.group(1)) or (match.group(2) or '')

for device_type, devices in scenario.get('distributed', {}).items():
    for device in devices:
        print(device_type, device['name'], resolve(device.get('host')) or '-')
EOF
}

is_this_host() {
  local host=$1
  [ "$host" = "$HOST_IP" ] || [ "$host" = localhost ] || [ "$host" = 127.0.0.1 ] \
    || hostname -I | tr ' ' '\n' | grep -qxF "$host"
}

deploy_device() {
  local device_type=$1 name=$2 host=$3
  local dir=$REPO_DIR/bare-composes/seqam-docker-compose-tree/$device_type/$name
  grep -q 'image:' "$dir/docker-compose.yaml" 2>/dev/null || return 0
  if [ "$host" = - ]; then
    warn "$device_type $name has no host in ScenarioConfig.json: start $dir/docker-compose.yaml on it yourself"
    return 0
  fi
  if is_this_host "$host"; then
    log "starting $device_type $name on this machine"
    (cd "$dir" && docker compose up -d --quiet-pull)
    return
  fi

  local target=$SSH_USER@$host remote_dir=seqam/$device_type/$name
  log "installing $device_type $name on $host"
  ssh "${SSH_OPTS[@]}" "$target" true || die "cannot ssh to $target without a password (see INSTALL.md)"
  ssh "${SSH_OPTS[@]}" "$target" "bash -s" <<EOF
set -e
$(declare -f install_docker)
install_docker
mkdir -p $remote_dir
EOF
  tar -C "$dir" -cf - . | ssh "${SSH_OPTS[@]}" "$target" "tar -C $remote_dir -xf -"
  local image
  for image in $(awk '$1 == "image:" {print $2}' "$dir/docker-compose.yaml" | sort -u); do
    case "$image" in
      "$PRIVATE_DOCKER_REGISTRY"/*)
        # The device pulls a published image itself; an image built here is copied to it.
        if ! ssh "${SSH_OPTS[@]}" "$target" \
          "sudo docker image inspect $image >/dev/null 2>&1 || sudo docker pull -q $image >/dev/null 2>&1"; then
          log "copying image $image to $host"
          docker save "$image" | gzip -1 | ssh "${SSH_OPTS[@]}" "$target" "gunzip | sudo docker load -q"
        fi
        ;;
    esac
  done
  ssh "${SSH_OPTS[@]}" "$target" "cd $remote_dir && sudo docker compose up -d --quiet-pull"
}

deploy_devices() {
  local device_type name host
  # The list is read from file descriptor 3, because ssh in deploy_device reads standard input.
  while read -r device_type name host <&3; do
    deploy_device "$device_type" "$name" "$host"
  done 3< <(list_devices)
}

wait_for_api() {
  local url=http://$HOST_IP:$API_PORT/health
  log "waiting for the API at $url"
  for _ in $(seq 1 60); do
    curl -fsS "$url" >/dev/null 2>&1 && return
    sleep 5
  done
  die "the API does not answer; see 'docker compose logs edpapi' in $REPO_DIR/bare-composes/seqam-central"
}

main() {
  parse_args "$@"
  [ "$(id -u)" -ne 0 ] || die "run it as a normal user with sudo rights, not as root"
  log "installing the prerequisites"
  install_docker git python3 openssh-client docker-buildx
  ensure_docker_access "$@"
  HOST_IP=${HOST_IP:-$(default_host_ip)}
  [ -n "$HOST_IP" ] || die "cannot find the address of this machine; pass --host"
  log "this machine is $HOST_IP"

  [ "$SKIP_SIGNOZ" = true ] || install_signoz
  configure
  load_config
  [ "$SKIP_BUILD" = true ] || get_images
  start_central
  wait_for_api
  [ "$SKIP_DEVICES" = true ] || deploy_devices

  cat <<EOF

SeQaM $VERSION is installed.
  Web console and API: http://$HOST_IP:$API_PORT/   (API docs: http://$HOST_IP:$API_PORT/docs)
  SigNoz:              http://$HOST_IP:8080/
  Grafana:             http://$HOST_IP:8300/
  Configuration:       $(config_path)
EOF
}

main "$@"
