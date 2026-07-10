#!/usr/bin/env bash
# Attach to (or create) a persistent tmux session running the Grok CLI.
set -euo pipefail

SESSION="${TMUX_SESSION:-${1:-grok}}"
WORKDIR="${WORKDIR:-${HOME:-/tmp}}"
GROK_BIN="${GROK_BIN:-}"

export COLORTERM=truecolor
export TERM="${TERM:-tmux-256color}"

if [[ ! "$SESSION" =~ ^[a-zA-Z0-9_-]{1,32}$ ]]; then
  echo "Invalid session name: $SESSION" >&2
  exit 1
fi

# Resolve grok binary
if [ -z "$GROK_BIN" ]; then
  if [ -x "${HOME}/.grok/bin/grok" ]; then
    GROK_BIN="${HOME}/.grok/bin/grok"
  elif command -v grok >/dev/null 2>&1; then
    GROK_BIN="$(command -v grok)"
  else
    echo "Grok CLI not found. Install Grok Build CLI and/or set GROK_BIN." >&2
    sleep 5
    exit 1
  fi
fi

if tmux has-session -t "$SESSION" 2>/dev/null; then
  exec tmux attach -t "$SESSION"
fi

if [ "$SESSION" = "grok" ] || [ "${AUTO_CREATE_SESSION:-1}" = "1" ]; then
  mkdir -p "$WORKDIR"
  tmux new-session -d -s "$SESSION" -c "$WORKDIR"
  tmux send-keys -t "$SESSION" "export COLORTERM=truecolor; exec '$GROK_BIN'" Enter
  exec tmux attach -t "$SESSION"
fi

printf '\r\ntmux session "%s" does not exist.\r\n' "$SESSION"
printf 'Create via SSH: tmux new -s %s -c %s\r\n' "$SESSION" "$WORKDIR"
sleep 5
exit 1
