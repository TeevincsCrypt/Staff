"""Who may change things.

Fly.io's sign-in protects the whole dashboard while the Sprite URL is private (the default).
On top of that, every request that changes something needs STAFF's own password or the CLI token,
so reading and approving stay separate even if the URL is made public for a demo.
"""
import hashlib
import hmac
import secrets
import time

from fastapi import HTTPException, Request

from .. import config

COOKIE = "staff_session"
GUEST_COOKIE = "staff_guest"
DAYS = 14
_failures: list[float] = []


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    return salt.hex() + ":" + hashlib.scrypt(password.encode(), salt=salt, n=2**14, r=8, p=1).hex()


def set_password(password: str) -> None:
    config.save_local({"password_hash": hash_password(password),
                       "session_secret": config.local().get("session_secret") or secrets.token_hex(32)})


def check_password(password: str) -> bool:
    stored = config.local().get("password_hash")
    if not stored:
        raise HTTPException(503, "No password is set. Run: staff set-password")
    _failures[:] = [t for t in _failures if time.time() - t < 300]
    if len(_failures) >= 10:
        raise HTTPException(429, "Too many attempts. Wait five minutes.")
    salt, digest = stored.split(":")
    ok = hmac.compare_digest(
        hashlib.scrypt(password.encode(), salt=bytes.fromhex(salt), n=2**14, r=8, p=1).hex(), digest)
    if not ok:
        _failures.append(time.time())
    return ok


def _sign(expires: str) -> str:
    # Bound to the password hash, so changing the password signs everyone out.
    key = (config.local()["session_secret"] + config.local()["password_hash"]).encode()
    return hmac.new(key, expires.encode(), hashlib.sha256).hexdigest()


def new_session() -> str:
    expires = str(int(time.time() + DAYS * 86400))
    return f"{expires}.{_sign(expires)}"


def is_writer(request: Request) -> str | None:
    """Returns how the caller proved themselves, or None."""
    token = config.local().get("cli_token", "")
    if token and hmac.compare_digest(request.headers.get("authorization", "").encode(), f"Bearer {token}".encode()):
        return "cli"
    expires, _, signature = request.cookies.get(COOKIE, "").partition(".")
    if expires.isdigit() and int(expires) > time.time() and config.local().get("password_hash") \
            and hmac.compare_digest(signature.encode(), _sign(expires).encode()):
        return "dashboard"
    return None


def writer(request: Request) -> str:
    via = is_writer(request)
    if not via:
        raise HTTPException(401, "Sign in to make changes.")
    return via


# ---- Visitors. A guest pass only says "the same browser as before". It never grants the owner's rights.

def _sign_guest(guest: str) -> str:
    return hmac.new(config.local()["session_secret"].encode(), f"guest:{guest}".encode(), hashlib.sha256).hexdigest()


def new_guest() -> tuple[str, str]:
    """Returns (visitor ID, signed cookie value)."""
    guest = secrets.token_hex(12)
    return guest, f"{guest}.{_sign_guest(guest)}"


def guest_of(request: Request) -> str | None:
    guest, _, signature = request.cookies.get(GUEST_COOKIE, "").partition(".")
    if guest and config.local().get("session_secret") and hmac.compare_digest(signature.encode(), _sign_guest(guest).encode()):
        return guest
    return None
