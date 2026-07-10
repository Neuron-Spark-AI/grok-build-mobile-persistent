# Grok Build Mobile Persistent

**Run [Grok](https://x.ai) from your phone. Keep the session alive when the network drops.**

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![GitHub](https://img.shields.io/badge/GitHub-Neuron--Spark--AI-111)](https://github.com/Neuron-Spark-AI/grok-build-mobile-persistent)

Password-protected, **mobile-first** web terminal for the **Grok CLI**, backed by **tmux** on your server.

- Browser closes or Wi‑Fi dies → **Grok keeps running**
- Reopen the PWA → attach the **same** session  
- Long jobs / agent goals continue on the host, not only in the tab  

> This project is an **access layer**. It does **not** ship xAI API keys or a Grok subscription. You install the official Grok CLI and sign in with **your** account.

---

## Why it exists

Desktop SSH is fine at a desk. On a phone, you need:

1. A real keyboard-friendly compose UI  
2. Tool approve buttons that do not fight the soft keyboard  
3. **Persistence** — agent work must not die when the radio drops  

This stack gives you that: **auth → reverse proxy → ttyd → tmux → `grok`**.

```
Phone / laptop browser
        │  HTTPS
        ▼
 Reverse proxy (Caddy, Tunnel, …)
        │
   ┌────┴────┐
   │  Auth   │  cookie session
   │  API    │
   └────┬────┘
        │ forward_auth
   ┌────▼────┐
   │  ttyd   │  web terminal
   └────┬────┘
        │
   ┌────▼────┐
   │  tmux   │  survives disconnects
   │  + grok │
   └─────────┘
```

---

## Features

| Feature | Detail |
|---------|--------|
| Mobile PWA | Add to Home Screen on Android (Chrome) |
| Secure login | Email + password cookie; rate-limited |
| Persistent session | tmux named session (default `grok`) |
| Conversation switch | Optional list/resume of Grok session IDs on the host |
| History view | Read scrollback / chat history when available |
| Your infrastructure | VPS, home lab, Docker, or tunnel — you choose |

---

## Quick start (summary)

```bash
git clone https://github.com/Neuron-Spark-AI/grok-build-mobile-persistent.git
cd grok-build-mobile-persistent

# Optional guided installer (creates .env + venv):
./install.sh
# or noninteractive:
# ./install.sh --noninteractive --email you@example.com --password '…' --origin https://your.host

# Manual alternative:
python3 -m venv .venv && source .venv/bin/activate
pip install -r auth/requirements.txt
cp .env.example .env && chmod 600 .env   # edit credentials + PUBLIC_ORIGIN

# Auth API
set -a; source .env; set +a
uvicorn auth.app:app --host 127.0.0.1 --port 7126

# Terminal (second shell) — requires tmux + ttyd + Grok CLI
ttyd -a -p 7125 -i 127.0.0.1 -b /terminal -W -P 5 \
  -I ./terminal-mobile.html ./scripts/attach-grok.sh
```

Put **HTTPS** in front (see [docs/DOMAINS.md](docs/DOMAINS.md) and [docs/INSTALL.md](docs/INSTALL.md)).  
Open `https://your-origin/login.html` on your phone → **Add to Home Screen**.

**Detailed install paths** (VPS + domain, no domain, Docker, Cloudflare Tunnel): [docs/INSTALL.md](docs/INSTALL.md)

---

## Install with Grok Build (agent-friendly)

If you use Grok as a coding agent on a server, you can paste:

> Clone `https://github.com/Neuron-Spark-AI/grok-build-mobile-persistent`, read `docs/INSTALL.md` and `docs/GROK_BUILD_AGENT.md`, install for user `$USER` with public origin `https://…` (or set up Cloudflare Tunnel if I have no domain), create a strong login, start services, and print the mobile URL and “Add to Home Screen” steps. Do not commit secrets.

See [docs/GROK_BUILD_AGENT.md](docs/GROK_BUILD_AGENT.md).

---

## Configuration

See [`.env.example`](.env.example). Important variables:

| Variable | Purpose |
|----------|---------|
| `GROKBUILD_EMAIL` / `GROKBUILD_PASSWORD` | Web login |
| `SESSION_SECRET` | Cookie HMAC (`openssl rand -hex 32`) |
| `PUBLIC_ORIGIN` | Your public HTTPS origin (CORS) |
| `GROK_BIN` | Path to `grok` if not on `PATH` |
| `WORKDIR` | cwd for new Grok sessions |
| `TMUX_SESSION` | tmux session name (default `grok`) |

Never commit `.env`.

---

## Security

This exposes a shell as the OS user that runs ttyd/tmux. Read [SECURITY.md](SECURITY.md).

Use HTTPS, strong passwords, localhost-bound services, and do not share one deployment across untrusted people.

---

## Documentation

| Doc | Contents |
|-----|----------|
| [docs/INSTALL.md](docs/INSTALL.md) | Full install profiles |
| [docs/DOMAINS.md](docs/DOMAINS.md) | Free HTTPS / no-domain options |
| [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) | Components |
| [docs/MOBILE.md](docs/MOBILE.md) | PWA tips |
| [docs/GROK_BUILD_AGENT.md](docs/GROK_BUILD_AGENT.md) | Agent install prompt |
| [SECURITY.md](SECURITY.md) | Hardening |

---

## Screenshots

<p align="center">
  <img src="docs/images/login.png" alt="Login screen" width="280" />
  &nbsp;
  <img src="docs/images/mobile-terminal.png" alt="Mobile terminal" width="280" />
</p>

<p align="center">
  <img src="docs/images/architecture.png" alt="Architecture" width="720" />
</p>

Sanitized product visuals only — no private chats or credentials. See [docs/images/README.md](docs/images/README.md).

---

## Requirements

- Linux host recommended (Ubuntu 22.04/24.04 tested as a target profile)  
- [Grok CLI](https://x.ai) installed and authenticated for **your** user  
- `tmux`, `python3` 3.10+, `ttyd`  
- Reverse proxy or tunnel for HTTPS  

---

## License

[MIT](LICENSE) © Neuron Spark AI

---

## Disclaimer

Not affiliated with xAI. “Grok” and related marks belong to their owners. This is community infrastructure for running the CLI you already have rights to use.
