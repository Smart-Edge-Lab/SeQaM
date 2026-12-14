#!/bin/bash
# Creates small Ubuntu 24.04 virtual machines on the local KVM host (libvirt, qemu:///system) from the
# Ubuntu cloud image, to try out ../../install.sh. See INSTALL.md, "Trying it out on KVM virtual machines".
#
# Usage:
#   ./cloud-vms.sh create <name> [memory-MiB] [vcpus] [disk-size]   create and start a VM, print its IP
#   ./cloud-vms.sh ip <name>                                        print the IP of a VM
#   ./cloud-vms.sh delete <name>                                    stop a VM and delete it with its disks
#
# The VMs get the user "ubuntu" with passwordless sudo and your ~/.ssh/id_ed25519.pub (or id_rsa.pub)
# as authorized key. They use the libvirt "default" NAT network and the "default" storage pool.

set -euo pipefail

export LIBVIRT_DEFAULT_URI=${LIBVIRT_DEFAULT_URI:-qemu:///system}
POOL=${SEQAM_VM_POOL:-default}
NETWORK=${SEQAM_VM_NETWORK:-default}
IMAGE_URL=${SEQAM_VM_IMAGE_URL:-https://cloud-images.ubuntu.com/noble/current/noble-server-cloudimg-amd64.img}
BASE_VOLUME=seqam-noble-base.qcow2
CACHE_DIR=${XDG_CACHE_HOME:-$HOME/.cache}/seqam-vms

die() { echo "ERROR: $*" >&2; exit 1; }

ssh_public_key() {
  for key in ~/.ssh/id_ed25519.pub ~/.ssh/id_rsa.pub; do
    [ -f "$key" ] && { cat "$key"; return; }
  done
  die "no ~/.ssh/id_ed25519.pub or ~/.ssh/id_rsa.pub; create one with ssh-keygen"
}

ensure_base_volume() {
  virsh vol-info --pool "$POOL" "$BASE_VOLUME" >/dev/null 2>&1 && return
  mkdir -p "$CACHE_DIR"
  local image="$CACHE_DIR/$(basename "$IMAGE_URL")"
  if [ ! -f "$image" ]; then
    curl -fL -o "$image.part" "$IMAGE_URL" || die "could not download $IMAGE_URL"
    mv -f "$image.part" "$image"
  fi
  virsh vol-create-as "$POOL" "$BASE_VOLUME" "$(stat -c %s "$image")" --format qcow2 >/dev/null
  virsh vol-upload --pool "$POOL" "$BASE_VOLUME" "$image"
}

vm_ip() {
  local name=$1 ip=''
  for _ in $(seq 1 90); do
    ip=$(virsh domifaddr "$name" --source lease 2>/dev/null | awk '/ipv4/ {sub(/\/.*/, "", $4); print $4; exit}')
    [ -n "$ip" ] && { echo "$ip"; return; }
    sleep 2
  done
  die "$name got no IP address"
}

create() {
  local name=$1 memory=${2:-2048} vcpus=${3:-2} disk=${4:-30G}
  virsh dominfo "$name" >/dev/null 2>&1 && die "a VM named $name already exists"
  command -v xorriso >/dev/null || die "please install xorriso"
  ensure_base_volume

  local tmp
  tmp=$(mktemp -d)
  trap 'rm -rf "$tmp"' RETURN
  cat > "$tmp/user-data" <<EOF
#cloud-config
hostname: $name
users:
  - name: ubuntu
    sudo: ALL=(ALL) NOPASSWD:ALL
    shell: /bin/bash
    ssh_authorized_keys:
      - $(ssh_public_key)
package_update: false
EOF
  printf 'instance-id: %s\nlocal-hostname: %s\n' "$name" "$name" > "$tmp/meta-data"
  xorriso -as mkisofs -quiet -V cidata -J -r -o "$tmp/seed.iso" "$tmp/user-data" "$tmp/meta-data"

  virsh vol-create-as "$POOL" "$name.qcow2" "$disk" --format qcow2 \
    --backing-vol "$BASE_VOLUME" --backing-vol-format qcow2 >/dev/null
  virsh vol-create-as "$POOL" "$name-seed.iso" "$(stat -c %s "$tmp/seed.iso")" --format raw >/dev/null
  virsh vol-upload --pool "$POOL" "$name-seed.iso" "$tmp/seed.iso"

  virt-install --name "$name" --memory "$memory" --vcpus "$vcpus" \
    --disk "vol=$POOL/$name.qcow2,bus=virtio" \
    --disk "vol=$POOL/$name-seed.iso,device=cdrom" \
    --os-variant ubuntu24.04 --network "network=$NETWORK" \
    --import --graphics none --noautoconsole >/dev/null
  vm_ip "$name"
}

delete() {
  local name=$1
  virsh destroy "$name" >/dev/null 2>&1 || true
  virsh undefine "$name" --remove-all-storage >/dev/null 2>&1 || true
  for volume in "$name.qcow2" "$name-seed.iso"; do
    virsh vol-delete --pool "$POOL" "$volume" >/dev/null 2>&1 || true
  done
}

case "${1:-}" in
  create) shift; [ $# -ge 1 ] || die "usage: $0 create <name> [memory-MiB] [vcpus] [disk-size]"; create "$@" ;;
  ip) [ $# -eq 2 ] || die "usage: $0 ip <name>"; vm_ip "$2" ;;
  delete) [ $# -eq 2 ] || die "usage: $0 delete <name>"; delete "$2" ;;
  *) sed -n '2,12p' "$0"; exit 1 ;;
esac
