# Install prompt for coding agents (Grok Build, etc.)

Copy-paste to an agent that has shell access on the target machine:

```text
Clone https://github.com/Neuron-Spark-AI/grok-build-mobile-persistent
Read README.md, docs/INSTALL.md, docs/DOMAINS.md, and SECURITY.md.

Install Grok Build Mobile Persistent for the current user:
- Create a Python venv and install auth/requirements.txt
- Create .env from .env.example with a strong random password and SESSION_SECRET
- Prefer Cloudflare Tunnel if no public domain / no open ports; otherwise Caddy + domain
- Start auth (uvicorn :7126) and ttyd (:7125) bound to 127.0.0.1
- Ensure the Grok CLI is installed and logged in for this OS user
- Set PUBLIC_ORIGIN to the final HTTPS URL
- Do not commit .env or print secrets in public logs
- When done, print: mobile login URL, how to add to home screen, how to tmux attach

Everything must stay in English. No production secrets from other hosts.
```

Adjust the public origin URL to your environment before sending.
