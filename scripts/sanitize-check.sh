#!/usr/bin/env bash
# Fail if the tree looks like it contains secrets or personal production leftovers.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

FAIL=0

if [ -f .env ]; then
  echo "FAIL: .env must not be in the tree"
  FAIL=1
fi

# Real-looking secrets / personal production markers
while IFS= read -r -d '' f; do
  case "$f" in
    ./vendor/*|./.git/*|./scripts/sanitize-check.sh|*.png|*.jpg|*.svg|./docs/images/*) continue ;;
  esac
  # production personal markers
  if grep -EIq 'andre@neuronspark|/home/genesini|grokbuild\.neuronspark\.ai' "$f" 2>/dev/null; then
    echo "FAIL: personal/production marker in $f"
    FAIL=1
  fi
  # private key material
  if grep -EIq 'BEGIN OPENSSH PRIVATE KEY|BEGIN RSA PRIVATE KEY|ghp_[a-zA-Z0-9]{20,}|sk-[a-zA-Z0-9]{20,}' "$f" 2>/dev/null; then
    echo "FAIL: secret-looking token in $f"
    FAIL=1
  fi
done < <(find . -type f -print0)

# Portuguese UI leftovers in HTML (not docs discussing translation)
if grep -RInE --include='*.html' --exclude-dir=vendor --exclude-dir=.git \
  'lang="pt-BR"|>Entrar</|>Senha<|Conversa sem título|>Histórico</' . 2>/dev/null | head -20; then
  echo "FAIL: Portuguese UI strings still present in HTML"
  FAIL=1
fi

if [ "$FAIL" -ne 0 ]; then
  echo "sanitize-check FAILED"
  exit 1
fi
echo "sanitize-check OK"
