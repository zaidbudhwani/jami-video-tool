"""Accounts for the website: each person has their own login, saved settings and videos.

users.json (in the data folder) holds {username: {salt, hash, admin}}. Passwords are scrypt-hashed.
A signed cookie keeps people logged in. Add people with manage_users.py, or from the admin page.
"""
import base64
import hashlib
import hmac
import json
import os
import re
import secrets
import threading
import time
from pathlib import Path

from jami_tool.config import DATA_DIR

USERS_FILE = DATA_DIR / "users.json"
SECRET_FILE = DATA_DIR / "secret.key"
USER_RE = re.compile(r"^[a-z0-9][a-z0-9_.-]{1,31}$")
COOKIE = "jami_session"
SESSION_DAYS = 30
LOCAL_USER = "local"          # no-login mode: Start Video Maker.bat on the owner's own computer

_lock = threading.Lock()
_fails = {}                   # (ip, user) -> [count, locked_until]


def _hash(password, salt):
    return hashlib.scrypt(password.encode(), salt=salt, n=2 ** 14, r=8, p=1, dklen=32)


def load_users():
    try:
        return json.loads(USERS_FILE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def _save(users):
    USERS_FILE.parent.mkdir(parents=True, exist_ok=True)
    tmp = USERS_FILE.with_suffix(".tmp")
    tmp.write_text(json.dumps(users, indent=1), encoding="utf-8")
    os.replace(tmp, USERS_FILE)   # all-or-nothing: the old file stays until the new one is complete


def clean_name(name):
    name = (name or "").strip().lower()
    if name == LOCAL_USER:
        raise ValueError(f"'{LOCAL_USER}' is a reserved name. Pick another username.")
    if not USER_RE.match(name):
        raise ValueError("Username: 2-32 letters, numbers, dot, dash or underscore.")
    return name


def set_user(name, password, admin=None):
    name = clean_name(name)
    if len(password or "") < 6:
        raise ValueError("Password must be at least 6 characters.")
    with _lock:
        users = load_users()
        salt = secrets.token_bytes(16)
        old = users.get(name, {})
        users[name] = {"salt": salt.hex(), "hash": _hash(password, salt).hex(),
                       "admin": old.get("admin", False) if admin is None else bool(admin)}
        _save(users)
    return name


def remove_user(name):
    with _lock:
        users = load_users()
        users.pop(name, None)
        _save(users)


def check_login(ip, name, password):
    """True if the login is right. Five misses in a row lock that name+address out for a minute."""
    key = (ip, (name or "").strip().lower())
    now = time.time()
    count, until = _fails.get(key, [0, 0])
    anywhere = _fails.get(("*", key[1]), [0, 0])   # misses for this name from ANY address
    if until > now or anywhere[1] > now:
        return None
    u = load_users().get(key[1])
    # Always hash, even for unknown names, so timing doesn't reveal which names exist
    salt = bytes.fromhex(u["salt"]) if u else b"\0" * 16
    ok = hmac.compare_digest(_hash(password or "", salt).hex(), u["hash"] if u else "x" * 64) and bool(u)
    if ok:
        _fails.pop(key, None)
        _fails.pop(("*", key[1]), None)
        return key[1]
    wide = _fails.setdefault(("*", key[1]), [0, 0])
    wide[0] += 1
    if wide[0] >= 20:
        wide[0], wide[1] = 0, now + 60
    count += 1
    _fails[key] = [count, now + 60 if count >= 5 else 0]
    if count >= 5:
        _fails[key][0] = 0
    return False


def _secret():
    if not SECRET_FILE.exists():
        SECRET_FILE.parent.mkdir(parents=True, exist_ok=True)
        SECRET_FILE.write_text(secrets.token_hex(32), encoding="utf-8")
    return SECRET_FILE.read_text(encoding="utf-8").strip().encode()


def make_cookie(name):
    exp = str(int(time.time()) + SESSION_DAYS * 86400)
    tag = (load_users().get(name) or {}).get("hash", "")[:12]
    payload = base64.urlsafe_b64encode(f"{name}|{exp}|{tag}".encode()).decode()
    sig = hmac.new(_secret(), payload.encode(), hashlib.sha256).hexdigest()
    return f"{payload}.{sig}"


def read_cookie(value):
    """The username in a valid, unexpired cookie whose account still exists, else None."""
    try:
        payload, sig = (value or "").rsplit(".", 1)
        good = hmac.new(_secret(), payload.encode(), hashlib.sha256).hexdigest()
        if not hmac.compare_digest(sig, good):
            return None
        name, exp, tag = base64.urlsafe_b64decode(payload.encode()).decode().split("|")
        user = load_users().get(name)
        if int(exp) < time.time() or not user or not hmac.compare_digest(tag, user["hash"][:12]):
            return None   # expired, deleted account, or the password was changed since this cookie was made
        return name
    except (ValueError, TypeError):
        return None


def is_admin(name):
    if name == LOCAL_USER:
        return True
    return bool(load_users().get(name, {}).get("admin"))


def bootstrap():
    """Make the first accounts on a fresh host from environment settings (no shell needed there).

    ADMIN_USER/ADMIN_PASSWORD -> the owner account. APP_PASSWORD (the old shared password) -> 'jami'.
    Only creates accounts that don't exist yet, so changing a password later is done in the app.
    """
    from dotenv import dotenv_values
    env = {**dotenv_values(DATA_DIR / ".env"), **dotenv_values(Path(__file__).resolve().parent.parent / ".env"),
           **{k: v for k, v in os.environ.items() if k in ("ADMIN_USER", "ADMIN_PASSWORD", "APP_PASSWORD")}}
    users = load_users()
    admin, apw = (env.get("ADMIN_USER") or "").strip().lower(), (env.get("ADMIN_PASSWORD") or "").strip()
    if admin and apw and admin not in users:
        set_user(admin, apw, admin=True)
    shared = (env.get("APP_PASSWORD") or "").strip()
    if shared and len(shared) >= 6 and "jami" not in load_users():
        set_user("jami", shared)
