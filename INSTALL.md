# Installing SeQaM

`install.sh` installs the whole platform with one command. You run it on the machine that shall become the
**central host**, and it does the following:

1. installs Docker and the tools it needs;
2. installs [SigNoz](https://signoz.io), the tracing back end SeQaM stores its data in, the official way, with
   [SigNoz Foundry](https://github.com/SigNoz/foundry) (Docker Compose);
3. installs the configuration into `~/.seqam_fh_dortmund_project_emulate` and points it at this machine;
4. pulls the SeQaM container images of this version from Docker Hub
   ([smartedgefhdo](https://hub.docker.com/u/smartedgefhdo)); if they are not published, it builds them from this
   source tree instead (see [Container images](#container-images));
5. starts the central stack: the SeQaM API with its web console, RabbitMQ, Redis, Kafka and Grafana;
6. installs and starts the agents on every device listed in `ScenarioConfig.json` that has a `host`, over ssh;
7. waits until the API answers and prints the URLs.

You can run it again at any time, for example after you change `ScenarioConfig.json`: it skips what is installed
already, reuses the images it has and recreates only the containers whose configuration changed.

## Requirements

- **Central host**: Ubuntu 22.04 or 24.04 (other apt-based systems may work), x86-64 or arm64, at least 4 CPU cores,
  8 GB RAM (4 GB works for a small test) and 30 GB of free disk space. Internet access to download packages and
  container images.
- **Device hosts** (the machines whose CPU, memory and network SeQaM shall load and measure): Ubuntu, 1 GB RAM
  or more.
- A user with `sudo` rights on every machine. Don't run the script as root.
- For the devices: ssh login **without a password** from the central host to the user on each device host (key
  based), and `sudo` **without a password** there. Test it with `ssh <user>@<device-host> sudo true`.
- Open ports on the central host for the devices: 8000 (API), 4317 (OTLP traces). For you: 8000, 8080 (SigNoz)
  and 8300 (Grafana).

## Quick start

On the central host:

```bash
git clone https://github.com/Smart-Edge-Lab/SeQaM.git
cd SeQaM
cp src/main/Central/Configuration/ScenarioConfig.json my-scenario.json
# edit my-scenario.json: list your devices, see below
./install.sh --scenario my-scenario.json
```

At the end the script prints where to find everything:

| What | URL |
|---|---|
| SeQaM web console (type commands such as `help`) | `http://<central-host>:8000/` |
| API documentation | `http://<central-host>:8000/docs` |
| SigNoz (traces of the experiments) | `http://<central-host>:8080/` |
| Grafana | `http://<central-host>:8300/` |

## Describing your devices

The devices are listed in `ScenarioConfig.json`, described in detail in the specification
([Scenario Configuration File](seqam-specification.md#scenario-configuration-file)). For the installation, every
device needs:

- `name`, under its device type (`server`, `ue`, ...);
- `host`: the address of the machine it runs on. Several devices can share one host. A device without `host` is not
  installed by the script (it prints where its compose file is, so you can start it yourself);
- `component_type` and `port`: the SeQaM components that shall run on it and their ports.

| component_type | What it does |
|---|---|
| `distributed_event_manager` | generates CPU and memory load, reports CPU, memory and network metrics |
| `network_event_manager` | generates network traffic between devices (iperf3, port 5201) |
| `benchmark_agent` | answers the benchmark requests used for workload placement |
| `benchmark_client` | runs benchmarks against the benchmark agents |
| `net_spy` | captures network traffic statistics of the host |
| `local_resource_fetcher` | lets the API reach devices in a private network |

Example with one server and one client machine:

```json
{
  "distributed": {
    "server": [
      {
        "name": "server1",
        "host": "192.168.122.195",
        "component_type": ["distributed_event_manager", "benchmark_agent", "network_event_manager"],
        "port": [9001, 8081, 8887]
      }
    ],
    "ue": [
      {
        "name": "client1",
        "host": "192.168.122.226",
        "component_type": ["distributed_event_manager", "network_event_manager"],
        "port": [9001, 8887]
      }
    ]
  }
}
```

## Options

```text
./install.sh [options]
  --host IP          address of this machine that the devices can reach (default: the source address of
                     the default route)
  --scenario FILE    copy FILE to the configuration directory as ScenarioConfig.json before installing
  --ssh-user USER    user for ssh to the device hosts (default: the current user)
  --skip-signoz      do not install or start SigNoz (use DATABASE_ENDPOINT/OTLP_URL from the env file)
  --build            build all images from this source tree instead of pulling the published ones
  --skip-build       neither pull nor build the images (they must exist already)
  --skip-devices     install only this machine, not the devices of ScenarioConfig.json
```

Environment variables: `FOUNDRY_VERSION` (the SigNoz Foundry release, default `v0.5.0`), `SIGNOZ_DIR` (where the
SigNoz deployment is kept, default `~/signoz`), `SEQAM_ENV_FILE` (the env file name, default `env`) and
`SEQAM_IMAGE_NAMESPACE` (registry and namespace of the images, default `smartedgefhdo`, i.e. Docker Hub).

## Container images

The images are tagged with the platform version, which is the output of `git describe --tags` in the source tree,
for example `smartedgefhdo/seqam:v1.22.0-20261214-uat`. The script pulls them from Docker Hub, and every device
host pulls the images it needs itself. When an image of this version is not published, for example because you
changed the code or checked out a commit between two releases, the script builds all images from the source tree
with `api/bin/fast-build.sh --local` (no login needed) and copies them to the device hosts over ssh. `--build`
always builds them.

**Publishing the images** (maintainers, on a release tag): log in with `docker login` as a member of the
`smartedgefhdo` organization, then run

```bash
api/bin/fast-build.sh
```

It pushes to `PRIVATE_DOCKER_REGISTRY` of the env file in `~/.seqam_fh_dortmund_project_emulate` (`smartedgefhdo`
after `install.sh`; to use another env file, set `SEQAM_ENV_FILE` to its absolute path). It builds the images for amd64 and arm64 (where supported) and pushes them. It needs a Docker Buildx builder that
can build for several platforms, for example `docker buildx create --use` with QEMU installed
(`sudo apt-get install qemu-user-static`).

## What goes where

| Path | Content |
|---|---|
| `~/.seqam_fh_dortmund_project_emulate/` | configuration: `env`, `ScenarioConfig.json`, `ExperimentConfig.json`, the ssh key `ecdsa` |
| `~/signoz/` | SigNoz: `casting.yaml` and the generated Docker Compose files in `pours/deployment` |
| `bare-composes/seqam-central/` | the central stack (`docker compose ps` / `logs` there) |
| `bare-composes/seqam-docker-compose-tree/<type>/<name>/` | the compose file of every device |
| `~/seqam/<type>/<name>/` on a device host | the copy of that device's compose folder |

The script changes these keys of the `env` file (the previous version is kept as `env.bak`): `SEQAM_CENTRAL_HOST`,
`CLUSTER_HOST`, `API_HOST`, `PRIVATE_DOCKER_REGISTRY`, `DATABASE_ENDPOINT` and `OTLP_URL`. It adds `API_PORT=8000`
if missing.

## Checking the installation

```bash
curl http://<central-host>:8000/health                          # {"version": ...}
curl http://<central-host>:8000/config/ScenarioConfig.json      # the devices that registered themselves
```

In the web console, type for example

```text
cpu_load src_device_type:server src_device_name:server1 cores:1 load:50 time:30s
```

The console shows the `stress-ng` command that `server1` runs and, 30 seconds later, how long it took; `top` on
that machine shows the load meanwhile.

## Not covered

- The [Agentless (ssh) Manager](seqam-specification.md#7-agentless-ssh-manager) is started separately with
  `src/main/agent-less/deploy.sh` on the machine it shall run on.
- Kubernetes deployments: see `k8s/deploy-central-cluster.md` and `k8s/deploy-side-cluster.md`.
- Routers, 5G modems, WiFi and MQTT devices are not installed: SeQaM reads them over the network, see their
  chapters in the specification.

## Trying it out on KVM virtual machines

`autoinstall/kvm/cloud-vms.sh` creates small Ubuntu 24.04 VMs from the official cloud image on a Linux PC with
KVM and libvirt (`virt-install`, `xorriso`). Each VM gets the user `ubuntu`, passwordless sudo and your
`~/.ssh/id_ed25519.pub`.

```bash
cd autoinstall/kvm
./cloud-vms.sh create seqam-central 4096 4 40G   # prints the IP, e.g. 192.168.122.9
./cloud-vms.sh create seqam-server 1024 2 20G    # e.g. 192.168.122.195
./cloud-vms.sh create seqam-client 1024 2 20G    # e.g. 192.168.122.226
```

The central VM needs ssh access to the device VMs. Give it a key, and authorize the key on the devices:

```bash
ssh ubuntu@192.168.122.9 'ssh-keygen -q -t ed25519 -N "" -f ~/.ssh/id_ed25519; cat ~/.ssh/id_ed25519.pub' > central.pub
for vm in 192.168.122.195 192.168.122.226; do ssh ubuntu@$vm 'cat >> ~/.ssh/authorized_keys' < central.pub; done
```

Copy the source tree and a scenario with the device VMs' addresses (like the example above) to the central VM, and
install:

```bash
rsync -a --exclude bare-composes/seqam-central ../../ ubuntu@192.168.122.9:SeQaM/
scp my-scenario.json ubuntu@192.168.122.9:
ssh ubuntu@192.168.122.9 'SeQaM/install.sh --scenario my-scenario.json'
```

Delete the VMs with `./cloud-vms.sh delete <name>`.
