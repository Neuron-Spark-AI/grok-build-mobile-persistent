# Domains & free HTTPS

You need a **public HTTPS origin** for a good mobile experience (secure cookies + PWA).

## Recommended: Cloudflare Tunnel

**Pros:** free tier, real HTTPS, works without opening ports, works behind CGNAT.  
**Cons:** depends on Cloudflare; quick tunnels may get a new hostname unless you use a named tunnel.

High-level:

1. Install `cloudflared`  
2. `cloudflared tunnel login` (named tunnel) **or** `cloudflared tunnel --url http://127.0.0.1:8080` for a quick test  
3. Point the tunnel at your local reverse proxy or static+API stack  
4. Put that `https://` origin into `PUBLIC_ORIGIN`

## Other options

| Option | When to use |
|--------|-------------|
| Your domain + Caddy / nginx | Best production UX |
| Tailscale Funnel | You already use Tailscale |
| ngrok / similar | Quick demos |
| sslip.io / nip.io | Public IP, no domain purchase |
| DuckDNS | Dynamic home IP + Caddy |
| localhost | Development only |

## Avoid

Unreliable “free TLD” domain mills. Prefer tunnel + optional real domain later.
