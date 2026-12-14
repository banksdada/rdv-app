"""Rate limiting, failed-login lockout, admin auth + TOTP, email deliverability.

In-memory limiters: correct for the single-container Coolify deployment.
If the API ever scales past one instance, move these counters to Redis.
"""

import hmac
import time
from collections import defaultdict
from datetime import datetime, timezone

from email_validator import validate_email
from fastapi import Header, HTTPException, Request

from .config import settings


def client_ip(request: Request) -> str:
    if settings.trust_proxy_headers:
        forwarded = request.headers.get("x-forwarded-for", "")
        if forwarded:
            return forwarded.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


class RateLimiter:
    """Per-IP fixed-window POST limiter + global daily hard cap."""

    def __init__(self) -> None:
        self._post_minutes: dict[str, list[float]] = defaultdict(list)
        self._daily_total: int = 0
        self._daily_date: str = ""

    def reset_daily_if_needed(self) -> None:
        today = datetime.now(timezone.utc).date().isoformat()
        if today != self._daily_date:
            self._daily_date = today
            self._daily_total = 0

    def check_public_post(self, ip: str) -> None:
        self.reset_daily_if_needed()
        if self._daily_total >= settings.max_daily_public_posts:
            raise HTTPException(status_code=429, detail="Daily limit reached. Please try again tomorrow.")
        now = time.time()
        stamps = [t for t in self._post_minutes[ip] if now - t < 60]
        if len(stamps) >= settings.public_post_per_minute_per_ip:
            raise HTTPException(status_code=429, detail="Too many requests. Please wait a minute and try again.")
        stamps.append(now)
        self._post_minutes[ip] = stamps
        self._daily_total += 1


limiter = RateLimiter()


class AdminGuard:
    """Token + optional TOTP, with failed-attempt lockout per IP."""

    def __init__(self) -> None:
        self._failures: dict[str, list[float]] = defaultdict(list)

    def _recent_failures(self, ip: str) -> list[float]:
        window = settings.admin_fail_window_minutes * 60
        now = time.time()
        self._failures[ip] = [t for t in self._failures[ip] if now - t < window]
        return self._failures[ip]

    def is_locked_out(self, ip: str) -> bool:
        return len(self._recent_failures(ip)) >= settings.admin_fail_max

    def record_failure(self, ip: str) -> None:
        self._failures[ip].append(time.time())

    def record_success(self, ip: str) -> None:
        self._failures[ip] = []


admin_guard = AdminGuard()


def _is_admin_jwt(authorization: str | None) -> bool:
    """A logged-in admin account (slice 8) also satisfies admin endpoints."""
    if not authorization or not authorization.startswith("Bearer "):
        return False
    try:
        from .auth import decode_token
        from .db import engine as _engine
        from .models import User as _User
        from sqlmodel import Session as _Session

        payload = decode_token(authorization[7:], "access")
        if payload.get("role") != "admin":
            return False
        with _Session(_engine) as session:
            user = session.get(_User, payload["sub"])
            return bool(user and user.is_active and user.role == "admin" and payload.get("ver", 0) == getattr(user, "token_version", 0))
    except Exception:
        return False


def require_admin(request: Request, authorization: str | None = Header(default=None),
                  x_admin_totp: str | None = Header(default=None, alias="X-Admin-TOTP")) -> None:
    if _is_admin_jwt(authorization):
        return
    if not settings.admin_api_token:
        raise HTTPException(status_code=503, detail="Admin API is not configured")
    ip = client_ip(request)
    if admin_guard.is_locked_out(ip):
        raise HTTPException(status_code=429, detail="Too many failed attempts. Try again later.")
    expected = f"Bearer {settings.admin_api_token}"
    if not authorization or not hmac.compare_digest(authorization, expected):
        admin_guard.record_failure(ip)
        raise HTTPException(status_code=401, detail="Unauthorized")
    if settings.admin_totp_secret:
        import pyotp

        if not x_admin_totp or not pyotp.TOTP(settings.admin_totp_secret).verify(x_admin_totp, valid_window=1):
            admin_guard.record_failure(ip)
            raise HTTPException(status_code=401, detail="Unauthorized")
    admin_guard.record_success(ip)


def email_domain_deliverable(email: str) -> bool:
    """True if the domain exists and can receive mail (MX/A lookup)."""
    try:
        validate_email(email, check_deliverability=True)
        return True
    except Exception:
        return False
