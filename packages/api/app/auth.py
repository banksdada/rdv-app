"""Account auth (slice 2): pbkdf2 password hashing, JWT sessions, login lockout.

Stdlib hashing (no native deps): pbkdf2_hmac SHA-256, 600k iterations,
per-password random salt, constant-time verification.
"""

import hashlib
import hmac
import secrets
import time
from collections import defaultdict
from datetime import datetime, timedelta, timezone

import jwt
from fastapi import Depends, Header, HTTPException, Request
from sqlmodel import Session

from .config import settings
from .db import get_session
from .models import User

ITERATIONS = 600_000


def _secret() -> str:
    if settings.auth_secret:
        return settings.auth_secret
    if settings.app_env == "production":
        raise HTTPException(status_code=503, detail="Auth is not configured")
    return "dev-only-secret-change-me"


def hash_password(password: str) -> str:
    salt = secrets.token_hex(16)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt), ITERATIONS)
    return f"pbkdf2_sha256${ITERATIONS}${salt}${dk.hex()}"


def verify_password(password: str, stored: str) -> bool:
    try:
        scheme, iterations, salt, expected = stored.split("$")
        if scheme != "pbkdf2_sha256":
            return False
        dk = hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt), int(iterations))
        return hmac.compare_digest(dk.hex(), expected)
    except Exception:
        return False


def _make_token(user: User, token_type: str, delta: timedelta) -> str:
    now = datetime.now(timezone.utc)
    payload = {
        "sub": user.id,
        "email": user.email,
        "role": user.role,
        "ver": getattr(user, "token_version", 0),
        "type": token_type,
        "iat": now,
        "exp": now + delta,
    }
    return jwt.encode(payload, _secret(), algorithm="HS256")


def make_access_token(user: User) -> str:
    return _make_token(user, "access", timedelta(hours=settings.access_token_hours))


def make_reset_token(user: User) -> str:
    return _make_token(user, "reset", timedelta(minutes=settings.reset_token_minutes))


def token_hash(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def decode_token(token: str, expected_type: str) -> dict:
    try:
        payload = jwt.decode(token, _secret(), algorithms=["HS256"])
    except Exception:
        raise HTTPException(status_code=401, detail="Invalid or expired token")
    if payload.get("type") != expected_type:
        raise HTTPException(status_code=401, detail="Invalid or expired token")
    return payload


def get_current_user(authorization: str | None = Header(default=None), session: Session = Depends(get_session)) -> User:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Not logged in")
    payload = decode_token(authorization[7:], "access")
    user = session.get(User, payload["sub"])
    if not user or not user.is_active or payload.get("ver", 0) != getattr(user, "token_version", 0):
        raise HTTPException(status_code=401, detail="Not logged in")
    return user


def require_roles(*roles: str):
    def checker(user: User = Depends(get_current_user)) -> User:
        if user.role not in roles:
            raise HTTPException(status_code=403, detail="Forbidden")
        return user

    return checker


class LoginGuard:
    """5 failed logins per email+IP within 15 minutes -> lockout (item 3 pattern)."""

    def __init__(self) -> None:
        self._failures: dict[str, list[float]] = defaultdict(list)

    def key(self, email: str, ip: str) -> str:
        return f"{email.lower()}:{ip}"

    def _recent(self, key: str) -> list[float]:
        now = time.time()
        self._failures[key] = [t for t in self._failures[key] if now - t < 15 * 60]
        return self._failures[key]

    def is_locked(self, email: str, ip: str) -> bool:
        return len(self._recent(self.key(email, ip))) >= 5

    def record_failure(self, email: str, ip: str) -> None:
        self._failures[self.key(email, ip)].append(time.time())

    def record_success(self, email: str, ip: str) -> None:
        self._failures[self.key(email, ip)] = []


login_guard = LoginGuard()
