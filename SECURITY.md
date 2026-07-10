# Security

## Reporting a vulnerability

Please open a **private** security advisory on GitHub or email the maintainers listed on the organization profile. Do not open a public issue for secret leaks.

## What this project is

A password-protected web shell that attaches to a **server-side tmux** session running the Grok CLI. Anyone with the login can use that shell as the configured OS user.

## Hardening checklist

- Use a **strong unique password** and long `SESSION_SECRET`
- Terminate **HTTPS** in front of the app (Caddy, Cloudflare Tunnel, etc.)
- Keep `auth` and `ttyd` bound to **127.0.0.1**; only the reverse proxy is public
- Do not commit `.env`
- Restrict who can log in; rotate credentials after staff changes
- Treat the host like a personal workstation — do not share one instance across untrusted users

## Secrets policy

This repository must never contain API keys, OAuth tokens, production passwords, private conversation data, or personal host paths.
