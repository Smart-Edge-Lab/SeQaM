#!/usr/bin/env bash
#
# install-glab.sh — install the GitLab CLI (`glab`) so this repo can talk to a
# self-hosted GitLab such as https://git.inf.fh-dortmund.de
#
# `glab` is the official GitLab CLI (https://gitlab.com/gitlab-org/cli). It
# speaks the GitLab REST/GraphQL API and works against any GitLab instance —
# gitlab.com or a self-hosted one — so it can create projects, open MRs, etc.
#
# Usage:
#   scripts/install-glab.sh              # install pinned version into ~/.local/bin
#   GLAB_VERSION=1.107.0 scripts/install-glab.sh
#   PREFIX=/usr/local scripts/install-glab.sh   # system-wide (needs write perms)
#
# After installing, authenticate against the university GitLab once:
#   glab auth login --hostname git.inf.fh-dortmund.de
# (paste a Personal Access Token with the `api` and `write_repository` scopes,
#  created at https://git.inf.fh-dortmund.de/-/user_settings/personal_access_tokens)
#
set -euo pipefail

GLAB_VERSION="${GLAB_VERSION:-1.107.0}"
PREFIX="${PREFIX:-$HOME/.local}"
BIN_DIR="$PREFIX/bin"

log() { printf '\033[1;34m==>\033[0m %s\n' "$*"; }
err() { printf '\033[1;31merror:\033[0m %s\n' "$*" >&2; exit 1; }

# --- already installed? -----------------------------------------------------
if command -v glab >/dev/null 2>&1; then
  installed="$(glab --version 2>/dev/null | grep -oE '[0-9]+\.[0-9]+\.[0-9]+' | head -n1 || true)"
  if [ "$installed" = "$GLAB_VERSION" ]; then
    log "glab $GLAB_VERSION already installed at $(command -v glab)"
    exit 0
  fi
  log "glab ${installed:-unknown} found; installing $GLAB_VERSION into $BIN_DIR"
fi

# --- detect platform --------------------------------------------------------
os="$(uname -s)"
arch="$(uname -m)"
case "$os" in
  Linux)  os="linux" ;;
  Darwin) os="darwin" ;;
  *) err "unsupported OS: $os (install glab manually from https://gitlab.com/gitlab-org/cli/-/releases)" ;;
esac
case "$arch" in
  x86_64|amd64) arch="amd64" ;;
  aarch64|arm64) arch="arm64" ;;
  *) err "unsupported architecture: $arch" ;;
esac

asset="glab_${GLAB_VERSION}_${os}_${arch}.tar.gz"
url="https://gitlab.com/gitlab-org/cli/-/releases/v${GLAB_VERSION}/downloads/${asset}"

# --- download & install -----------------------------------------------------
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT

log "downloading $asset"
if ! curl -fsSL "$url" -o "$tmp/$asset"; then
  err "download failed: $url"
fi

log "extracting"
tar -xzf "$tmp/$asset" -C "$tmp"

# Release tarballs contain bin/glab
glab_bin="$(find "$tmp" -type f -name glab | head -n1)"
[ -n "$glab_bin" ] || err "glab binary not found inside $asset"

mkdir -p "$BIN_DIR"
install -m 0755 "$glab_bin" "$BIN_DIR/glab"

log "installed glab $GLAB_VERSION -> $BIN_DIR/glab"

case ":$PATH:" in
  *":$BIN_DIR:"*) ;;
  *) log "note: $BIN_DIR is not on your PATH — add it, e.g.:"
     printf '     echo '\''export PATH="%s:$PATH"'\'' >> ~/.bashrc\n' "$BIN_DIR" ;;
esac

"$BIN_DIR/glab" --version
