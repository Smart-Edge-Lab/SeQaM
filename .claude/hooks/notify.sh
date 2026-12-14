#!/usr/bin/env bash
#
# Generic notification hook: pings you when an AI CLI agent changes state
# (busy / idle / waiting for input). Provider-agnostic — it POSTs to whatever
# webhook URL you configure, so it works with Slack, Discord, Telegram,
# ntfy.sh, or any custom endpoint.
#
# Wiring:
#   - Claude Code fires it via the hooks in .claude/settings.json.
#   - Any other tool can invoke it manually:
#       echo '{"message":"Copilot is waiting for your response"}' \
#           | .claude/hooks/notify.sh
#
# Configuration (from the repo-root .env, which should be gitignored, or the
# environment — the environment wins):
#   NOTIFY_WEBHOOK_URL   full URL to POST the message to (required to send)
#   NOTIFY_FIELD         JSON field name for the text (default: "text")
#
# The hook never blocks the agent: on any misconfiguration or failure it exits 0.
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/../.." && pwd)"
ENV_FILE="$REPO_ROOT/.env"

read_env() {  # read_env VAR_NAME -> prints value from .env (no full sourcing)
  [[ -f "$ENV_FILE" ]] || return 0
  grep -E "^[[:space:]]*$1[[:space:]]*=" "$ENV_FILE" \
    | tail -n1 | cut -d= -f2- \
    | sed -e 's/^[[:space:]]*//' -e 's/[[:space:]]*$//' \
          -e 's/^"//' -e "s/^'//" -e 's/"$//' -e "s/'$//"
}

WEBHOOK_URL="${NOTIFY_WEBHOOK_URL:-$(read_env NOTIFY_WEBHOOK_URL)}"
FIELD="${NOTIFY_FIELD:-$(read_env NOTIFY_FIELD)}"
FIELD="${FIELD:-text}"

if [[ -z "$WEBHOOK_URL" ]]; then
  echo "notify: NOTIFY_WEBHOOK_URL not set in $ENV_FILE or env — skipping" >&2
  exit 0
fi

# Read the hook payload from stdin only when it is a pipe/file. If stdin is a
# terminal (interactive/ad-hoc invocation), `cat` would block on EOF.
PAYLOAD=""
[[ ! -t 0 ]] && PAYLOAD="$(cat || true)"

# Message precedence: 1st CLI arg > NOTIFY_MESSAGE env > payload .message > default.
MSG="${1:-${NOTIFY_MESSAGE:-}}"
if [[ -z "$MSG" ]]; then
  MSG="$(printf '%s' "$PAYLOAD" | jq -r '.message // empty' 2>/dev/null || true)"
fi
[[ -z "$MSG" ]] && MSG="An AI CLI agent is waiting for your response."

CWD="$(printf '%s' "$PAYLOAD" | jq -r '.cwd // empty' 2>/dev/null || true)"
[[ -z "$CWD" ]] && CWD="$REPO_ROOT"

TEXT="🤖 $MSG
📁 $(basename "$CWD")"

BODY="$(jq -n --arg field "$FIELD" --arg text "$TEXT" '{($field): $text}')"

curl -sS --max-time 10 -X POST \
  -H 'Content-Type: application/json' \
  --data "$BODY" \
  "$WEBHOOK_URL" \
  -o /dev/null || echo "notify: send failed" >&2

exit 0
