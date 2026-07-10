#!/usr/bin/env python3
"""Smoke tests — no production secrets; uses env or skips."""
from __future__ import annotations

import os
import sys
import urllib.error
import urllib.request

BASE = os.environ.get("GROKBUILD_BASE_URL", "http://127.0.0.1:7126").rstrip("/")
EMAIL = os.environ.get("GROKBUILD_EMAIL", "")
PASSWORD = os.environ.get("GROKBUILD_PASSWORD", "")


def get(path: str) -> tuple[int, str]:
    req = urllib.request.Request(BASE + path)
    try:
        with urllib.request.urlopen(req, timeout=10) as r:
            return r.status, r.read().decode()
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode()


def main() -> int:
    code, body = get("/api/health")
    assert code == 200, f"health expected 200 got {code} {body}"
    print("OK health", body[:120])

    if not EMAIL or not PASSWORD:
        print("SKIP login tests (set GROKBUILD_EMAIL and GROKBUILD_PASSWORD to exercise login)")
        return 0

    # login would require POST JSON — optional full path in CI with test env only
    print("OK env credentials present (login path not fully exercised in smoke)")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except AssertionError as e:
        print("FAIL", e, file=sys.stderr)
        raise SystemExit(1)
