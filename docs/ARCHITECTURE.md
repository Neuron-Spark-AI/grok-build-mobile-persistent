# Architecture

## Components

| Component | Role |
|-----------|------|
| `login.html` | Mobile login UI |
| `terminal-mobile.html` | xterm.js UI, compose box, history, session switch |
| `auth/app.py` | FastAPI: login cookie, forward_auth verify, session list/switch, WS ticket |
| `ttyd` | WebSocket terminal server |
| `scripts/attach-grok.sh` | Attach/create tmux + start `grok` |
| `scripts/switch-grok-session.sh` | Restart grok with `--resume` or new session |
| Reverse proxy | TLS, static files, path routing, auth gate |

## Persistence model

| Event | Result |
|-------|--------|
| Browser tab closed | tmux + grok keep running |
| Network drop | same |
| Reconnect | Same tmux session |
| Long agent goal | Continues on server |
| Host reboot | Session lost unless you add boot units / tmux resurrect (optional) |

## Trust boundary

Anyone with the web password acts as the OS user running ttyd. Deploy only on machines you trust and accounts you control.
