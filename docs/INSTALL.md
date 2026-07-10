# Install guide

All steps are in **English**. Pick the profile that matches what you have.

## Prerequisites (all profiles)

1. **Grok CLI** installed for your Linux user and logged in (`grok` works in a normal SSH session).  
2. Packages: `tmux`, `python3`, `python3-venv`, `ttyd` (or install ttyd from upstream).  
3. A machine that stays on (VPS, mini PC, always-on laptop).

Clone:

```bash
git clone https://github.com/Neuron-Spark-AI/grok-build-mobile-persistent.git
cd grok-build-mobile-persistent
python3 -m venv .venv && source .venv/bin/activate
pip install -r auth/requirements.txt
cp .env.example .env && chmod 600 .env
```

Edit `.env`:

```bash
GROKBUILD_EMAIL=you@example.com
GROKBUILD_PASSWORD='use-a-long-random-password'
SESSION_SECRET="$(openssl rand -hex 32)"
PUBLIC_ORIGIN=https://your-public-https-origin
WORKDIR=$HOME
```

---

## Profile A — VPS + your domain (Caddy)

1. Point DNS **A/AAAA** at the server.  
2. Install [Caddy](https://caddyserver.com/).  
3. Adapt `deploy/Caddyfile.example` (replace host and `root` path).  
4. Install systemd units from `deploy/*.service` (replace `YOUR_USER` and paths).  
5. `sudo systemctl enable --now grokbuild-auth grokbuild-ttyd`  
6. Reload Caddy.  
7. Open `https://your.domain/login.html`.

---

## Profile B — VPS, no domain (sslip.io)

If you have a public IP `203.0.113.10`:

- Origin might look like `https://203-0-113-10.sslip.io`  
- Configure Caddy for that hostname (Let’s Encrypt usually works if ports 80/443 are open).  
- Set `PUBLIC_ORIGIN` to that URL.

---

## Profile C — No open ports (Cloudflare Tunnel) **recommended free HTTPS**

1. Create a free Cloudflare account.  
2. Install `cloudflared` on the server.  
3. Run a tunnel to `http://127.0.0.1:8080` (or your Caddy local port) — see [DOMAINS.md](DOMAINS.md).  
4. Set `PUBLIC_ORIGIN` to the `https://….trycloudflare.com` or named tunnel hostname.  
5. Start auth + ttyd on localhost; tunnel is the only public entry.

---

## Profile D — Docker

Use or extend `docker-compose.yml` (if present) so:

- auth listens internally  
- ttyd listens internally  
- one reverse proxy publishes 443  

Bind-mount a host directory for `HOME` so Grok’s login and tmux state persist.

---

## Profile E — Local laptop only

```bash
# terminals:
uvicorn auth.app:app --host 127.0.0.1 --port 7126
ttyd -a -p 7125 -i 127.0.0.1 -b /terminal -W -I ./terminal-mobile.html ./scripts/attach-grok.sh
```

Open `http://127.0.0.1:…` only on that machine. For a phone on the same LAN you need HTTPS for reliable PWA cookies — prefer a tunnel even at home.

---

## Verify

```bash
curl -s http://127.0.0.1:7126/api/health
# {"ok":true,...}
```

Sign in on the phone → type a prompt → turn airplane mode on for 30s → reconnect → same session.

---

## Updating

```bash
git pull
source .venv/bin/activate
pip install -r auth/requirements.txt
sudo systemctl restart grokbuild-auth grokbuild-ttyd   # if using systemd
```
