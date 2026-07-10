#!/usr/bin/env bash
# Grok Build Mobile Persistent — installer (English)
# Usage:
#   ./install.sh
#   ./install.sh --noninteractive --email you@example.com --password-env GB_PASS --origin https://example.com
set -euo pipefail

ROOT="$(cd "$(dirname "$0")" && pwd)"
cd "$ROOT"

NONINTERACTIVE=0
EMAIL="${GROKBUILD_EMAIL:-}"
PASSWORD="${GROKBUILD_PASSWORD:-}"
PASSWORD_ENV=""
ORIGIN="${PUBLIC_ORIGIN:-}"
METHOD="${INSTALL_METHOD:-auto}"  # auto|local|systemd
WORKDIR_VAL="${WORKDIR:-$HOME}"
VENV_DIR="${VENV_DIR:-$ROOT/.venv}"

while [[ $# -gt 0 ]]; do
  case "$1" in
    --noninteractive) NONINTERACTIVE=1; shift ;;
    --email) EMAIL="${2:-}"; shift 2 ;;
    --password) PASSWORD="${2:-}"; shift 2 ;;
    --password-env) PASSWORD_ENV="${2:-}"; shift 2 ;;
    --origin) ORIGIN="${2:-}"; shift 2 ;;
    --method) METHOD="${2:-}"; shift 2 ;;
    --workdir) WORKDIR_VAL="${2:-}"; shift 2 ;;
    -h|--help)
      sed -n '2,8p' "$0"
      exit 0
      ;;
    *) echo "Unknown option: $1" >&2; exit 1 ;;
  esac
done

if [[ -n "$PASSWORD_ENV" ]]; then
  PASSWORD="${!PASSWORD_ENV:-}"
fi

prompt() {
  local var="$1" msg="$2" def="${3:-}"
  if [[ "$NONINTERACTIVE" -eq 1 ]]; then
    return 0
  fi
  local cur="${!var:-}"
  if [[ -n "$cur" ]]; then
    return 0
  fi
  if [[ -n "$def" ]]; then
    read -r -p "$msg [$def]: " cur
    cur="${cur:-$def}"
  else
    read -r -p "$msg: " cur
  fi
  printf -v "$var" '%s' "$cur"
}

echo "==> Grok Build Mobile Persistent installer"
echo "    Root: $ROOT"
echo

# Detect tools
have() { command -v "$1" >/dev/null 2>&1; }

echo "==> Checking prerequisites"
MISSING=()
have python3 || MISSING+=("python3")
have tmux || MISSING+=("tmux")
have ttyd || MISSING+=("ttyd")
if [[ ${#MISSING[@]} -gt 0 ]]; then
  echo "Missing tools: ${MISSING[*]}"
  echo "Install examples (Debian/Ubuntu):"
  echo "  sudo apt update && sudo apt install -y python3 python3-venv tmux"
  echo "  # ttyd: see https://github.com/tsl0922/ttyd/releases or distro packages"
  if [[ "$NONINTERACTIVE" -eq 1 ]]; then
    exit 1
  fi
  read -r -p "Continue anyway? [y/N] " ans
  [[ "${ans,,}" == "y" ]] || exit 1
fi

GROK_RESOLVED=""
if [[ -n "${GROK_BIN:-}" && -x "${GROK_BIN}" ]]; then
  GROK_RESOLVED="$GROK_BIN"
elif [[ -x "${HOME}/.grok/bin/grok" ]]; then
  GROK_RESOLVED="${HOME}/.grok/bin/grok"
elif have grok; then
  GROK_RESOLVED="$(command -v grok)"
fi
if [[ -z "$GROK_RESOLVED" ]]; then
  echo "WARNING: Grok CLI not found. Install and log in with your own account before using the terminal."
else
  echo "    Grok CLI: $GROK_RESOLVED"
fi

prompt EMAIL "Login email" "you@example.com"
if [[ -z "$PASSWORD" ]]; then
  if [[ "$NONINTERACTIVE" -eq 1 ]]; then
    echo "ERROR: password required (--password or --password-env or GROKBUILD_PASSWORD)" >&2
    exit 1
  fi
  read -r -s -p "Login password (will not echo): " PASSWORD
  echo
  [[ -n "$PASSWORD" ]] || { echo "Password required"; exit 1; }
fi
prompt ORIGIN "Public HTTPS origin (or http://127.0.0.1:8080 for local)" "http://127.0.0.1:8080"
prompt WORKDIR_VAL "Grok working directory" "$HOME"

SECRET="$(openssl rand -hex 32 2>/dev/null || python3 -c 'import secrets;print(secrets.token_hex(32))')"

echo
echo "==> Writing .env (chmod 600)"
umask 077
cat > "$ROOT/.env" <<ENV
GROKBUILD_EMAIL=$EMAIL
GROKBUILD_PASSWORD=$PASSWORD
SESSION_SECRET=$SECRET
SESSION_MAX_AGE=604800
PUBLIC_ORIGIN=$ORIGIN
ALLOW_ORIGINS=$ORIGIN
WORKDIR=$WORKDIR_VAL
TMUX_SESSION=grok
GROK_BIN=$GROK_RESOLVED
HOME=$HOME
ENV
chmod 600 "$ROOT/.env"
echo "    Wrote $ROOT/.env"

echo "==> Python venv + dependencies"
python3 -m venv "$VENV_DIR"
# shellcheck disable=SC1091
source "$VENV_DIR/bin/activate"
pip install -q --upgrade pip
pip install -q -r "$ROOT/auth/requirements.txt"

echo "==> Smoke: import auth app"
python3 -c "import auth.app; print('    auth.app OK, auth_configured=', auth.app._auth_configured())"

echo
echo "==> Next steps"
echo "1) Start auth API:"
echo "   source $VENV_DIR/bin/activate"
echo "   set -a; source $ROOT/.env; set +a"
echo "   uvicorn auth.app:app --host 127.0.0.1 --port 7126"
echo
echo "2) Start terminal (other shell):"
echo "   set -a; source $ROOT/.env; set +a"
echo "   ttyd -a -p 7125 -i 127.0.0.1 -b /terminal -W -P 5 \\"
echo "     -I $ROOT/terminal-mobile.html $ROOT/scripts/attach-grok.sh"
echo
echo "3) Put HTTPS in front of static files + reverse proxy."
echo "   See docs/INSTALL.md and docs/DOMAINS.md (Cloudflare Tunnel recommended without a domain)."
echo "   Example Caddyfile: deploy/Caddyfile.example"
echo
echo "4) Open: $ORIGIN/login.html"
echo "   Email: $EMAIL"
echo "   Add to Home Screen on Android Chrome for the best mobile experience."
echo
echo "IMPORTANT: Your Grok CLI subscription/login is separate. This installer never ships xAI keys."
echo "Done."
