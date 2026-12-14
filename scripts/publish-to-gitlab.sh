#!/usr/bin/env bash
#
# publish-to-gitlab.sh — create a project on a (self-hosted) GitLab and push
# the current repo to it, using the `glab` CLI (see install-glab.sh).
#
# Usage:
#   scripts/publish-to-gitlab.sh [PROJECT_NAME]
#
# Environment overrides:
#   GITLAB_HOST   GitLab instance          (default: git.inf.fh-dortmund.de)
#   GITLAB_GROUP  namespace/group to create the project under (default: your user)
#   VISIBILITY    private | internal | public                 (default: private)
#   REMOTE_NAME   git remote to add                           (default: origin)
#
# Requires prior authentication:
#   glab auth login --hostname "$GITLAB_HOST"
#
set -euo pipefail

GITLAB_HOST="${GITLAB_HOST:-git.inf.fh-dortmund.de}"
VISIBILITY="${VISIBILITY:-private}"
REMOTE_NAME="${REMOTE_NAME:-origin}"
PROJECT_NAME="${1:-$(basename "$(pwd)")}"

log() { printf '\033[1;34m==>\033[0m %s\n' "$*"; }
err() { printf '\033[1;31merror:\033[0m %s\n' "$*" >&2; exit 1; }

command -v glab >/dev/null 2>&1 || err "glab not found — run scripts/install-glab.sh first"
export GITLAB_HOST

# Ensure we are in a git repo with at least one commit.
git rev-parse --git-dir >/dev/null 2>&1 || err "not a git repository (run 'git init' first)"
git rev-parse HEAD >/dev/null 2>&1 || err "no commits yet — make an initial commit first"

# Verify authentication against the target host.
if ! glab auth status --hostname "$GITLAB_HOST" >/dev/null 2>&1; then
  err "not authenticated to $GITLAB_HOST — run: glab auth login --hostname $GITLAB_HOST"
fi

# Build the create arguments. glab repo create accepts a "group/name" path.
if [ -n "${GITLAB_GROUP:-}" ]; then
  repo_path="$GITLAB_GROUP/$PROJECT_NAME"
else
  repo_path="$PROJECT_NAME"
fi

log "creating $VISIBILITY project '$repo_path' on $GITLAB_HOST"
# Create the remote project only (--skipGitInit: don't let glab touch the local
# repo); we wire up the remote and push ourselves so the behaviour is explicit.
glab repo create "$repo_path" \
  --"$VISIBILITY" \
  --skipGitInit \
  --description "Published from $(basename "$(pwd)") via publish-to-gitlab.sh"

# HTTPS so glab's git credential helper (configured at `glab auth login`)
# handles authentication without needing an SSH key on the instance.
remote_url="https://${GITLAB_HOST}/${repo_path}.git"
if git remote get-url "$REMOTE_NAME" >/dev/null 2>&1; then
  git remote set-url "$REMOTE_NAME" "$remote_url"
else
  git remote add "$REMOTE_NAME" "$remote_url"
fi

branch="$(git symbolic-ref --short HEAD)"
log "pushing '$branch' to $REMOTE_NAME ($remote_url)"
git push -u "$REMOTE_NAME" "$branch"

log "done — remote '$REMOTE_NAME':"
git remote -v | grep "^$REMOTE_NAME" || true
