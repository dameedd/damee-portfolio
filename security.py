"""CSRF protection, sign-in checks, rate limits and input cleaning."""
import secrets
import time
from collections import defaultdict
from functools import wraps
from urllib.parse import urlparse

from flask import abort, redirect, request, session, url_for

_hits: dict[str, list[float]] = defaultdict(list)


def csrf_token():
    if "_csrf" not in session:
        session["_csrf"] = secrets.token_urlsafe(24)
    return session["_csrf"]


def check_csrf():
    sent = request.form.get("csrf_token", "").encode()
    expected = session.get("_csrf", "").encode()
    if not expected or not secrets.compare_digest(sent, expected):
        abort(400)


def admin_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if not session.get("admin_authenticated"):
            return redirect(url_for("admin.login", next=request.path))
        return fn(*args, **kwargs)
    return wrapper


def client_ip():
    forwarded = request.headers.get("X-Forwarded-For") or request.remote_addr or "unknown"
    return forwarded.split(",")[0].strip()


def too_many(key, limit, window=600, record=True):
    """In-memory limit. It is per server process and resets on restart."""
    now = time.monotonic()
    _hits[key] = [t for t in _hits[key] if now - t < window]
    if len(_hits[key]) >= limit:
        return True
    if record:
        _hits[key].append(now)
    return False


def safe_next(target, fallback):
    """Allow only paths on this site."""
    target = target or ""
    if (target.startswith("/") and not target.startswith("//")
            and "\\" not in target and target.isprintable()):
        return target
    return fallback


def safe_url(raw, schemes=("http", "https")):
    raw = (raw or "").strip()
    parsed = urlparse(raw)
    if parsed.scheme not in schemes:
        return ""
    if parsed.scheme in ("http", "https"):
        return raw if parsed.netloc else ""
    return raw if parsed.path else ""
