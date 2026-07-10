#!/usr/bin/env python3
"""Grok Build Mobile Persistent — web auth (cookie session + reverse-proxy forward_auth)."""
from __future__ import annotations

import hashlib
import hmac
import json
import os
import re
import secrets
import sqlite3
import subprocess
import time
from collections import defaultdict
from pathlib import Path
from urllib.parse import quote

from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel

ENV_PATH = Path(__file__).resolve().parent.parent / ".env"


def load_env() -> None:
    if not ENV_PATH.exists():
        return
    for line in ENV_PATH.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        os.environ.setdefault(key.strip(), value.strip())


load_env()

EMAIL = os.environ.get("GROKBUILD_EMAIL", "").strip()
PASSWORD = os.environ.get("GROKBUILD_PASSWORD", "")
SECRET = os.environ.get("SESSION_SECRET", "").strip() or secrets.token_hex(32)
MAX_AGE = int(os.environ.get("SESSION_MAX_AGE", "86400"))
COOKIE_NAME = os.environ.get("COOKIE_NAME", "grokbuild_session")
WS_TICKET_MAX_AGE = int(os.environ.get("WS_TICKET_MAX_AGE", "120"))

# Home for Grok CLI session metadata (never hardcode a specific user)
USER_HOME = Path(os.environ.get("GROK_USER_HOME") or os.environ.get("HOME") or Path.home())
GROK_HOME = Path(os.environ.get("GROK_HOME") or (USER_HOME / ".grok"))
GROK_SESSION_DB = GROK_HOME / "sessions" / "session_search.sqlite"
GROK_ACTIVE_FILE = GROK_HOME / "active_sessions.json"
GROK_SWITCH_SCRIPT = Path(
    os.environ.get(
        "GROK_SWITCH_SCRIPT",
        str(Path(__file__).resolve().parent.parent / "scripts" / "switch-grok-session.sh"),
    )
)
# Back-compat if scripts/ not used yet
if not GROK_SWITCH_SCRIPT.exists():
    alt = Path(__file__).resolve().parent.parent / "switch-grok-session.sh"
    if alt.exists():
        GROK_SWITCH_SCRIPT = alt

GROK_SESSION_ID_RE = re.compile(
    r"^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$"
)

# CORS: PUBLIC_ORIGIN or comma-separated ALLOW_ORIGINS; empty = reflect none (same-origin only)
_raw_origins = os.environ.get("ALLOW_ORIGINS") or os.environ.get("PUBLIC_ORIGIN") or ""
ALLOW_ORIGINS = [o.strip() for o in _raw_origins.split(",") if o.strip()]

app = FastAPI(title="Grok Build Mobile Auth", docs_url=None, redoc_url=None)
app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOW_ORIGINS or [],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

_failures: dict[str, list[float]] = defaultdict(list)
MAX_FAILURES = int(os.environ.get("LOGIN_MAX_FAILURES", "5"))
FAILURE_WINDOW = int(os.environ.get("LOGIN_FAILURE_WINDOW", "900"))


class LoginBody(BaseModel):
    email: str
    password: str


class GrokSwitchBody(BaseModel):
    session_id: str


def _sign(email: str, issued: int) -> str:
    payload = f"{email}|{issued}"
    sig = hmac.new(SECRET.encode(), payload.encode(), hashlib.sha256).hexdigest()
    return f"{payload}|{sig}"


def _cookie_token(request: Request) -> str:
    token = request.cookies.get(COOKIE_NAME, "").strip()
    if token.startswith('"') and token.endswith('"'):
        token = token[1:-1]
    return token


def _verify(token: str) -> bool:
    if not token or not EMAIL:
        return False
    try:
        email, issued, sig = token.rsplit("|", 2)
        issued_i = int(issued)
    except ValueError:
        return False
    if email != EMAIL:
        return False
    if time.time() - issued_i > MAX_AGE:
        return False
    expected = hmac.new(SECRET.encode(), f"{email}|{issued}".encode(), hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, sig)


def _sign_ws_ticket() -> str:
    issued = int(time.time())
    payload = f"ws|{issued}"
    sig = hmac.new(SECRET.encode(), payload.encode(), hashlib.sha256).hexdigest()[:32]
    return f"{issued}.{sig}"


def _verify_ws_ticket(ticket: str) -> bool:
    if not ticket:
        return False
    try:
        issued_s, sig = ticket.split(".", 1)
        issued = int(issued_s)
    except ValueError:
        return False
    if time.time() - issued > WS_TICKET_MAX_AGE:
        return False
    payload = f"ws|{issued}"
    expected = hmac.new(SECRET.encode(), payload.encode(), hashlib.sha256).hexdigest()[:32]
    return hmac.compare_digest(expected, sig)


def _client_ip(request: Request) -> str:
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        return forwarded.split(",")[0].strip()
    if request.client:
        return request.client.host
    return "unknown"


def _current_grok_session() -> str | None:
    if not GROK_ACTIVE_FILE.exists():
        return None
    try:
        data = json.loads(GROK_ACTIVE_FILE.read_text())
    except (json.JSONDecodeError, OSError):
        return None
    if isinstance(data, list) and data:
        session_id = data[0].get("session_id")
        if isinstance(session_id, str):
            return session_id
    return None


def _list_grok_sessions(limit: int = 50) -> list[dict[str, str | int]]:
    if not GROK_SESSION_DB.exists():
        return []
    try:
        conn = sqlite3.connect(f"file:{GROK_SESSION_DB}?mode=ro", uri=True, timeout=3)
        rows = conn.execute(
            """
            SELECT session_id, title, updated_at, cwd
            FROM session_docs
            ORDER BY updated_at DESC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()
        conn.close()
    except sqlite3.Error:
        return []
    sessions: list[dict[str, str | int]] = []
    for session_id, title, updated_at, cwd in rows:
        clean_title = (title or "").strip()
        sessions.append(
            {
                "id": session_id,
                "title": clean_title or "Untitled conversation",
                "updated_at": int(updated_at),
                "cwd": cwd or "",
            }
        )
    return sessions


USER_QUERY_RE = re.compile(r"<user_query>\s*(.*?)\s*</user_query>", re.DOTALL | re.IGNORECASE)


def _grok_session_cwd(session_id: str) -> str | None:
    if not GROK_SESSION_DB.exists():
        return None
    try:
        conn = sqlite3.connect(f"file:{GROK_SESSION_DB}?mode=ro", uri=True, timeout=3)
        row = conn.execute(
            "SELECT cwd FROM session_docs WHERE session_id = ? LIMIT 1",
            (session_id,),
        ).fetchone()
        conn.close()
        if row and row[0]:
            return str(row[0])
    except sqlite3.Error:
        return None
    return None


def _grok_session_dir(session_id: str) -> Path | None:
    cwd = _grok_session_cwd(session_id)
    candidates: list[Path] = []
    if cwd:
        candidates.append(GROK_HOME / "sessions" / quote(cwd, safe="") / session_id)
    sessions_root = GROK_HOME / "sessions"
    if sessions_root.is_dir():
        for entry in sessions_root.iterdir():
            if entry.is_dir():
                candidates.append(entry / session_id)
    seen: set[Path] = set()
    for path in candidates:
        if path in seen:
            continue
        seen.add(path)
        if path.is_dir():
            return path
    return None


def _extract_message_text(content: object) -> str:
    if content is None:
        return ""
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts: list[str] = []
        for item in content:
            if isinstance(item, str):
                parts.append(item)
            elif isinstance(item, dict) and item.get("type") == "text":
                parts.append(str(item.get("text", "")))
        return "\n".join(parts)
    return str(content)


def _clean_user_message(text: str) -> str:
    text = text.strip()
    if not text:
        return ""
    match = USER_QUERY_RE.search(text)
    if match:
        return match.group(1).strip()
    if "<user_info>" in text and "<user_query>" not in text:
        return ""
    if "conversation was summarized" in text.lower():
        return "[Conversation summary]"
    if len(text) > 4000:
        return text[:4000] + "…"
    return text


def _append_wrapped(lines: list[str], heading: str, body: str, max_chars: int = 12000) -> None:
    body = body.strip()
    if not body:
        return
    if len(body) > max_chars:
        body = body[:max_chars] + "\n… [message truncated]"
    lines.append(heading)
    lines.extend(body.splitlines())
    lines.append("")


def _load_grok_chat_history(session_id: str) -> list[str]:
    session_dir = _grok_session_dir(session_id)
    if not session_dir:
        return []
    history_path = session_dir / "chat_history.jsonl"
    if not history_path.exists():
        return []

    lines: list[str] = []
    try:
        raw_lines = history_path.read_text().splitlines()
    except OSError:
        return []

    for raw in raw_lines:
        if not raw.strip():
            continue
        try:
            row = json.loads(raw)
        except json.JSONDecodeError:
            continue
        kind = row.get("type", "")
        content = _extract_message_text(row.get("content"))
        if kind == "user":
            text = _clean_user_message(content)
            if text:
                _append_wrapped(lines, "── You ──", text, max_chars=6000)
        elif kind == "assistant":
            _append_wrapped(lines, "── Grok ──", content, max_chars=12000)
    return lines


def _grok_session_exists(session_id: str) -> bool:
    if not GROK_SESSION_DB.exists():
        return False
    try:
        conn = sqlite3.connect(f"file:{GROK_SESSION_DB}?mode=ro", uri=True, timeout=3)
        row = conn.execute(
            "SELECT 1 FROM session_docs WHERE session_id = ? LIMIT 1",
            (session_id,),
        ).fetchone()
        conn.close()
        return row is not None
    except sqlite3.Error:
        return False


def _rate_limited(ip: str) -> bool:
    now = time.time()
    window = [t for t in _failures[ip] if now - t < FAILURE_WINDOW]
    _failures[ip] = window
    return len(window) >= MAX_FAILURES


def _auth_configured() -> bool:
    return bool(EMAIL and PASSWORD)


@app.post("/api/login")
async def login(body: LoginBody, response: Response, request: Request):
    if not _auth_configured():
        return JSONResponse(
            {"ok": False, "error": "Server auth is not configured. Set GROKBUILD_EMAIL and GROKBUILD_PASSWORD."},
            status_code=503,
        )
    ip = _client_ip(request)
    if _rate_limited(ip):
        return JSONResponse({"ok": False, "error": "Too many attempts. Wait 15 minutes."}, status_code=429)

    email_ok = secrets.compare_digest(body.email.strip().lower(), EMAIL.lower())
    pass_ok = secrets.compare_digest(body.password, PASSWORD)
    if not (email_ok and pass_ok):
        _failures[ip].append(time.time())
        return JSONResponse({"ok": False, "error": "Incorrect email or password."}, status_code=401)

    token = _sign(EMAIL, int(time.time()))
    proto = request.headers.get("x-forwarded-proto", request.url.scheme)
    response.set_cookie(
        key=COOKIE_NAME,
        value=token,
        max_age=MAX_AGE,
        httponly=True,
        secure=(proto == "https"),
        samesite="none" if proto == "https" else "lax",
        path="/",
    )
    return {"ok": True, "redirect": "/terminal/"}


@app.get("/verify")
async def verify(request: Request):
    token = _cookie_token(request)
    if _verify(token):
        return Response(status_code=200, headers={"X-Auth-User": EMAIL})
    return Response(status_code=401)


@app.get("/api/grok-history")
async def grok_history(request: Request, session_id: str = ""):
    token = _cookie_token(request)
    if not _verify(token):
        return JSONResponse({"ok": False, "error": "unauthorized"}, status_code=401)

    target = session_id.strip() or (_current_grok_session() or "")
    if not target:
        return JSONResponse({"ok": False, "error": "No active conversation."}, status_code=404)
    if not GROK_SESSION_ID_RE.match(target):
        return JSONResponse({"ok": False, "error": "Invalid conversation ID."}, status_code=400)
    if not _grok_session_exists(target):
        return JSONResponse({"ok": False, "error": "Conversation not found."}, status_code=404)

    lines = _load_grok_chat_history(target)
    return {
        "ok": True,
        "session_id": target,
        "source": "chat_history" if lines else "empty",
        "line_count": len(lines),
        "lines": lines,
    }


@app.get("/api/grok-sessions")
async def grok_sessions(request: Request):
    token = _cookie_token(request)
    if not _verify(token):
        return JSONResponse({"ok": False, "error": "unauthorized"}, status_code=401)
    return {
        "ok": True,
        "current": _current_grok_session(),
        "sessions": _list_grok_sessions(),
    }


@app.post("/api/grok-switch")
async def grok_switch(body: GrokSwitchBody, request: Request):
    token = _cookie_token(request)
    if not _verify(token):
        return JSONResponse({"ok": False, "error": "unauthorized"}, status_code=401)

    session_id = body.session_id.strip()
    if session_id == "__new__":
        action = "new"
    elif GROK_SESSION_ID_RE.match(session_id):
        if not _grok_session_exists(session_id):
            return JSONResponse({"ok": False, "error": "Conversation not found."}, status_code=404)
        action = session_id
    else:
        return JSONResponse({"ok": False, "error": "Invalid conversation ID."}, status_code=400)

    if not GROK_SWITCH_SCRIPT.exists():
        return JSONResponse({"ok": False, "error": "Switch script is not available."}, status_code=500)

    try:
        result = subprocess.run(
            [str(GROK_SWITCH_SCRIPT), action],
            capture_output=True,
            text=True,
            timeout=20,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired):
        return JSONResponse({"ok": False, "error": "Failed to switch conversation."}, status_code=500)

    if result.returncode != 0:
        detail = (result.stderr or result.stdout or "Failed to switch conversation.").strip()
        return JSONResponse({"ok": False, "error": detail[:200]}, status_code=500)

    return {"ok": True, "session_id": session_id}


@app.get("/api/ws-ticket")
async def ws_ticket(request: Request):
    token = _cookie_token(request)
    if not _verify(token):
        return JSONResponse({"ok": False, "error": "unauthorized"}, status_code=401)
    return {"ok": True, "ticket": _sign_ws_ticket()}


@app.get("/api/ws-verify")
async def ws_verify(request: Request, ticket: str = ""):
    if not ticket:
        ticket = request.headers.get("x-ws-ticket", "")
    if _verify_ws_ticket(ticket):
        return Response(status_code=200, headers={"X-Auth-User": EMAIL or "user"})
    return Response(status_code=401)


@app.post("/api/logout")
async def logout(response: Response):
    response.delete_cookie(COOKIE_NAME, path="/")
    return {"ok": True}


@app.get("/api/health")
async def health():
    return {
        "ok": True,
        "service": "grok-build-mobile-persistent-auth",
        "auth_configured": _auth_configured(),
    }
