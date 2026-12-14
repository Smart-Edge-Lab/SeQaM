#!/usr/bin/env bash
#
# glab-login.sh — authenticate the GitLab CLI (`glab`) against the university
# GitLab at https://git.inf.fh-dortmund.de using a token from .env.
#
# Why this script exists (instead of a bare `glab auth login`):
# this instance is served under a "/01" path prefix (GitLab's relative_url_root),
# so its API lives at https://git.inf.fh-dortmund.de/01/api/v4/. A plain
# `glab auth login` points at https://git.inf.fh-dortmund.de/api/v4/, gets HTML
# back, and fails with:  API call failed: invalid character '<' ...
# We fix that by also setting glab's `subfolder` config for the host.
#
# The token is read from GITLAB_TOKEN in the environment, or from the gitignored
# .env file at the repo root (GITLAB_TOKEN=...). Create one with the `api` and
# `write_repository` scopes at:
#   https://git.inf.fh-dortmund.de/01/-/user_settings/personal_access_tokens
#
# Usage:
#   scripts/glab-login.sh
#   GITLAB_TOKEN=gl4pat-xxxx scripts/glab-login.sh    # token from env, no .env
#
set -euo pipefail

log() { printf '\033[1;34m==>\033[0m %s\n' "$*"; }
err() { printf '\033[1;31merror:\033[0m %s\n' "$*" >&2; exit 1; }

command -v glab >/dev/null 2>&1 || err "glab not found — run scripts/install-glab.sh first"

repo_root="$(git rev-parse --show-toplevel 2>/dev/null || pwd)"
env_file="$repo_root/.env"

# Load .env (without overriding vars already set in the environment).
if [ -f "$env_file" ]; then
  log "loading $env_file"
  set -a
  # shellcheck disable=SC1090
  . "$env_file"
  set +a
fi

GITLAB_HOST="${GITLAB_HOST:-git.inf.fh-dortmund.de}"
GITLAB_SUBFOLDER="${GITLAB_SUBFOLDER:-01}"

[ -n "${GITLAB_TOKEN:-}" ] || err "no token — set GITLAB_TOKEN or add GITLAB_TOKEN=... to $env_file
(create one at https://${GITLAB_HOST}/${GITLAB_SUBFOLDER}/-/user_settings/personal_access_tokens)"

log "authenticating glab to $GITLAB_HOST (subfolder: ${GITLAB_SUBFOLDER:-none})"
# --stdin keeps the token off the process command line / shell history.
printf '%s' "$GITLAB_TOKEN" | glab auth login --hostname "$GITLAB_HOST" --stdin

# `glab auth login` can't discover the /NN path prefix, so pin it explicitly.
# --host writes these under hosts.<host> in the global glab config.
glab config set api_protocol https --host "$GITLAB_HOST"
glab config set api_host "$GITLAB_HOST" --host "$GITLAB_HOST"
if [ -n "${GITLAB_SUBFOLDER:-}" ]; then
  glab config set subfolder "$GITLAB_SUBFOLDER" --host "$GITLAB_HOST"
fi

log "verifying"
glab auth status --hostname "$GITLAB_HOST"
