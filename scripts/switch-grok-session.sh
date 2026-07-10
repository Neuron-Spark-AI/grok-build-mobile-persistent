#!/usr/bin/env bash
# Restart Grok CLI inside the persistent tmux session (new or resume by session id).
set -euo pipefail

ACTION="${1:-}"
TMUX_TARGET="${TMUX_SESSION:-grok}"
GROK_BIN="${GROK_BIN:-}"
WORKDIR="${WORKDIR:-${HOME:-/tmp}}"

if [ -z "$ACTION" ]; then
  echo "usage: switch-grok-session.sh <session-id|new>" >&2
  exit 1
fi

if [ "$ACTION" != "new" ] && [[ ! "$ACTION" =~ ^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$ ]]; then
  echo "invalid session id: $ACTION" >&2
  exit 1
fi

if [ -z "$GROK_BIN" ]; then
  if [ -x "${HOME}/.grok/bin/grok" ]; then
    GROK_BIN="${HOME}/.grok/bin/grok"
  elif command -v grok >/dev/null 2>&1; then
    GROK_BIN="$(command -v grok)"
  else
    echo "Grok CLI not found. Set GROK_BIN." >&2
    exit 1
  fi
fi

stop_grok() {
  if pgrep -u "$(id -u)" -x grok >/dev/null 2>&1; then
    pkill -TERM -u "$(id -u)" -x grok || true
    sleep 0.8
    if pgrep -u "$(id -u)" -x grok >/dev/null 2>&1; then
      pkill -KILL -u "$(id -u)" -x grok || true
      sleep 0.4
    fi
  fi
}

stop_grok

mkdir -p "$WORKDIR"
if ! tmux has-session -t "$TMUX_TARGET" 2>/dev/null; then
  tmux new-session -d -s "$TMUX_TARGET" -c "$WORKDIR"
fi

if [ "$ACTION" = "new" ]; then
  tmux send-keys -t "$TMUX_TARGET" "export COLORTERM=truecolor; cd '$WORKDIR'; exec '$GROK_BIN'" Enter
else
  tmux send-keys -t "$TMUX_TARGET" "export COLORTERM=truecolor; cd '$WORKDIR'; exec '$GROK_BIN' --resume '$ACTION'" Enter
fi
