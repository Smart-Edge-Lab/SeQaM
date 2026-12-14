#!/bin/sh
# Seed a minimal Claude Code config so the agent can run non-interactively:
#   - mark onboarding complete (no first-run wizard)
#   - pre-trust /workspace (no trust dialog; required for --dangerously-skip-permissions)
# Then make sure /workspace holds a checkout of this repo. If nothing is mounted
# there (no .git), clone it so the container is self-contained.
set -e

CONFIG="${HOME}/.claude.json"
if [ ! -f "$CONFIG" ]; then
  cat > "$CONFIG" <<'EOF'
{
  "hasCompletedOnboarding": true,
  "bypassPermissionsModeAccepted": true,
  "projects": {
    "/workspace": { "hasTrustDialogAccepted": true }
  }
}
EOF
fi

# --- Auth --------------------------------------------------------------------
# ANTHROPIC_API_KEY (from .env) wins. Otherwise fall back to the host's `claude`
# login, bind-mounted read-only by docker-compose.yml. Without either, claude
# would start and immediately die with "Not logged in · Please run /login", so
# fail here instead with something actionable.
CREDS_SRC="${CLAUDE_CREDENTIALS_SRC:-/run/secrets/claude-credentials.json}"
CREDS_DST="${HOME}/.claude/.credentials.json"
if [ -n "${ANTHROPIC_API_KEY:-}" ]; then
  echo "==> auth: using ANTHROPIC_API_KEY"
elif [ -f "$CREDS_SRC" ]; then
  # Copy instead of reading the mount directly: Claude Code rewrites this file
  # when it refreshes the OAuth token, and the mount is read-only anyway.
  mkdir -p "$(dirname "$CREDS_DST")"
  cp "$CREDS_SRC" "$CREDS_DST"
  chmod 600 "$CREDS_DST"
  echo "==> auth: using host login from $CREDS_SRC"
else
  echo "==> auth: no ANTHROPIC_API_KEY, and no host login at $CREDS_SRC" >&2
  echo "    Fix by either:" >&2
  echo "      - setting ANTHROPIC_API_KEY in .env, or" >&2
  echo "      - running 'claude' on the host to log in (compose mounts it in)." >&2
  exit 1
fi

# --- Clone the current repo into /workspace ----------------------------------
# Skipped when a checkout is already present (e.g. bind-mounted via compose).
WORKSPACE="/workspace"
if [ ! -e "$WORKSPACE/.git" ]; then
  # Build the clone URL. REPO_URL wins if set; otherwise assemble an
  # authenticated HTTPS URL for the university GitLab from the same env vars
  # the rest of the tooling uses (see .env.example). The token keeps the clone
  # non-interactive; oauth2 is GitLab's username for token auth.
  if [ -z "${REPO_URL:-}" ]; then
    GITLAB_HOST="${GITLAB_HOST:-git.inf.fh-dortmund.de}"
    GITLAB_SUBFOLDER="${GITLAB_SUBFOLDER:-01}"
    GITLAB_PROJECT_PATH="${GITLAB_PROJECT_PATH:-iupig001/project-agnostic-template}"
    base="https://${GITLAB_HOST}"
    [ -n "$GITLAB_SUBFOLDER" ] && base="${base}/${GITLAB_SUBFOLDER}"
    if [ -n "${GITLAB_TOKEN:-}" ]; then
      base="https://oauth2:${GITLAB_TOKEN}@${GITLAB_HOST}"
      [ -n "$GITLAB_SUBFOLDER" ] && base="${base}/${GITLAB_SUBFOLDER}"
    fi
    REPO_URL="${base}/${GITLAB_PROJECT_PATH}.git"
  fi

  echo "==> cloning repo into $WORKSPACE"
  # Clone into a temp dir then move contents in, so a non-empty /workspace
  # (e.g. seeded volume) doesn't make `git clone` refuse.
  tmp="$(mktemp -d)"
  git clone "$REPO_URL" "$tmp/repo"
  mkdir -p "$WORKSPACE"
  # Move everything including dotfiles (.git, .claude, ...).
  cp -a "$tmp/repo/." "$WORKSPACE/"
  rm -rf "$tmp"
fi

exec "$@"
