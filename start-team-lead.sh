#!/bin/bash -x

.claude/hooks/notify-telegram.sh "start claude" </dev/null

out="$(claude --enable-auto-mode --chrome -p 'start team-lead agent' </dev/null)"
rc=$?

.claude/hooks/notify-telegram.sh "end claude $rc $out" </dev/null
