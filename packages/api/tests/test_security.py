"""global_test.md security bar — slice 1 scope. See SECURITY.md."""

import os

os.environ.setdefault("DATABASE_URL", "sqlite:///./test-rdv.db")
os.environ.setdefault("ADMIN_API_TOKEN", "test-admin-token")
os.environ.setdefault("EMAIL_DELIVERABILITY_CHECK", "false")

from datetime import timedelta

import pyotp
import pytest
from fastapi.testclient import TestClient
from sqlmodel import Session, select

from app.config import settings
from app.db import engine, init_db
from app.main import app
from app.models import ErrorLog, TasterRequest, utcnow
from app.security import limiter
from app.schemas import TasterCreate

client = TestClient(app)
ADMIN = {"Authorization": "Bearer test-admin-token"}


def setup_module():
    init_db()


def fresh_limiter():
    limiter._post_minutes.clear()
    limiter._daily_total = 0
    limiter._daily_date = ""


def payload(email: str) -> dict:
    return {"name": "Sec Test", "email": email, "year_group": "Year 9", "subjects": ["Maths"]}


def ip_headers(ip: str) -> dict:
    return {"X-Forwarded-For": ip}


# Item 1 — rate limit per IP -------------------------------------------------

def test_public_post_rate_limit_per_ip():
    fresh_limiter()
    ip = {"X-Forwarded-For": "203.0.113.10"}
    for i in range(5):
        r = client.post("/api/taster-requests", json=payload(f"rl{i}@example.com"), headers=ip)
        assert r.status_code == 201
    r = client.post("/api/taster-requests", json=payload("rl6@example.com"), headers=ip)
    assert r.status_code == 429
    # A different IP is unaffected.
    r = client.post("/api/taster-requests", json=payload("other@example.com"), headers=ip_headers("203.0.113.11"))
    assert r.status_code == 201


def test_daily_spend_cap_hard_stops(monkeypatch):
    fresh_limiter()
    monkeypatch.setattr(settings, "max_daily_public_posts", 2)
    ip = {"X-Forwarded-For": "203.0.113.20"}
    assert client.post("/api/taster-requests", json=payload("cap1@example.com"), headers=ip).status_code == 201
    assert client.post("/api/taster-requests", json=payload("cap2@example.com"), headers=ip).status_code == 201
    r = client.post("/api/taster-requests", json=payload("cap3@example.com"), headers=ip)
    assert r.status_code == 429
    fresh_limiter()


# Item 1 — dedupe same address within 10 minutes ----------------------------

def test_same_email_deduped_within_window():
    fresh_limiter()
    ip = {"X-Forwarded-For": "203.0.113.30"}
    assert client.post("/api/taster-requests", json=payload("dupe@example.com"), headers=ip).status_code == 201
    r = client.post("/api/taster-requests", json=payload("dupe@example.com"), headers=ip)
    assert r.status_code == 429
    # Age the row past the window -> allowed again.
    with Session(engine) as s:
        row = s.exec(select(TasterRequest).where(TasterRequest.email == "dupe@example.com")).first()
        row.created_at = utcnow() - timedelta(minutes=11)
        s.add(row)
        s.commit()
    assert client.post("/api/taster-requests", json=payload("dupe@example.com"), headers=ip).status_code == 201


# Item 1 — nonexistent email domains rejected (check on) --------------------

def test_deliverability_check_rejects_dead_domains(monkeypatch):
    monkeypatch.setattr(settings, "email_deliverability_check", True)
    monkeypatch.setattr("app.schemas.email_domain_deliverable", lambda e: False)
    with pytest.raises(Exception):
        TasterCreate(**payload("nobody@no-such-domain.invalid"))
    monkeypatch.setattr("app.schemas.email_domain_deliverable", lambda e: True)
    obj = TasterCreate(**payload("someone@example.com"))
    assert obj.email == "someone@example.com"


# Item 3 — failed login attempts lock out ------------------------------------

def test_admin_failed_attempts_lock_out():
    ip = {"X-Forwarded-For": "203.0.113.40"}
    for _ in range(5):
        r = client.get("/admin/products", headers={**ip, "Authorization": "Bearer wrong"})
        assert r.status_code == 401
    # Correct token now refused until the window passes.
    r = client.get("/admin/products", headers={**ip, "Authorization": "Bearer test-admin-token"})
    assert r.status_code == 429


def test_admin_totp_second_factor(monkeypatch):
    secret = pyotp.random_base32()
    monkeypatch.setattr(settings, "admin_totp_secret", secret)
    ip = {"X-Forwarded-For": "203.0.113.41"}
    # Token alone no longer enough.
    r = client.get("/admin/products", headers={**ip, **ADMIN})
    assert r.status_code == 401
    # Token + current TOTP passes.
    r = client.get("/admin/products", headers={**ip, **ADMIN, "X-Admin-TOTP": pyotp.TOTP(secret).now()})
    assert r.status_code == 200


def test_admin_path_comes_from_env():
    import subprocess
    import sys

    code = "from app.config import settings; print(settings.admin_prefix)"
    env = {**os.environ, "ADMIN_PATH": "/manage-x7f2", "DATABASE_URL": "sqlite:///./test-rdv.db"}
    out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, env=env, cwd="packages/api" if os.path.exists("packages/api") else ".")
    assert "/manage-x7f2" in out.stdout


# Item 2 — production hides docs/debug ---------------------------------------

def test_production_hides_docs():
    import subprocess
    import sys

    code = (
        "from fastapi.testclient import TestClient\n"
        "from app.main import app\n"
        "c = TestClient(app, raise_server_exceptions=False)\n"
        "print(c.get('/docs').status_code, c.get('/openapi.json').status_code)\n"
    )
    env = {**os.environ, "APP_ENV": "production", "DATABASE_URL": "sqlite:///./test-rdv.db",
           "ADMIN_API_TOKEN": "x", "EMAIL_DELIVERABILITY_CHECK": "false"}
    out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, env=env,
                         cwd="packages/api" if os.path.exists("packages/api") else ".")
    assert "404 404" in out.stdout, out.stdout + out.stderr


# Items 2+5 — errors logged, generic to visitors ------------------------------

def test_server_error_logged_and_generic():
    def boom():
        raise RuntimeError("kaboom-secret-detail")

    app.add_api_route("/test-boom", boom, methods=["GET"])
    c = TestClient(app, raise_server_exceptions=False)
    r = c.get("/test-boom")
    assert r.status_code == 500
    body = r.text
    assert "kaboom-secret-detail" not in body
    assert "Traceback" not in body
    with Session(engine) as s:
        row = s.exec(select(ErrorLog).where(ErrorLog.path == "/test-boom")).first()
    assert row is not None
    assert "RuntimeError" in row.trace
    # Admin can read the log.
    r = client.get("/admin/errors", headers={**ADMIN, "X-Forwarded-For": "203.0.113.50"})
    assert r.status_code == 200
    assert any(e["path"] == "/test-boom" for e in r.json())


# Item 8 — maintenance modes --------------------------------------------------

def test_maintenance_modes():
    fresh_limiter()
    ip = {"X-Forwarded-For": "203.0.113.60"}
    try:
        r = client.patch("/admin/settings/maintenance", headers=ADMIN, json={"mode": "closed"})
        assert r.status_code == 200
        assert client.get("/api/products").status_code == 503
        assert client.get("/health").status_code == 200
        assert client.get("/admin/products", headers=ADMIN).status_code == 200  # admins always in
        assert client.get("/api/maintenance").json()["mode"] == "closed"

        r = client.patch("/admin/settings/maintenance", headers=ADMIN, json={"mode": "readonly"})
        assert r.status_code == 200
        assert client.get("/api/products").status_code == 200
        r = client.post("/api/taster-requests", json=payload("ro@example.com"), headers=ip)
        assert r.status_code == 503
    finally:
        r = client.patch("/admin/settings/maintenance", headers=ADMIN, json={"mode": "off"})
        assert r.status_code == 200
    assert client.get("/api/products").status_code == 200


# Item 7 — mailer suppression ---------------------------------------------------

def test_mailer_suppression_and_config(monkeypatch):
    import app.mailer as mailer
    from app.mailer import MailNotConfigured, SuppressedAddress

    class FakeSMTP:
        instances = []

        def __init__(self, *a, **kw):
            FakeSMTP.instances.append(self)

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

        def starttls(self):
            pass

        def login(self, *a):
            pass

        def send_message(self, msg):
            self.sent = msg

    monkeypatch.setattr(mailer.smtplib, "SMTP", FakeSMTP)
    monkeypatch.setattr(settings, "smtp_host", "smtp.example.com")
    with Session(engine) as s:
        mailer.send_email(s, "ok@example.com", "hi", "body")
        assert len(FakeSMTP.instances) == 1
        mailer.suppress(s, "bounced@example.com", reason="hard-bounce")
        with pytest.raises(SuppressedAddress):
            mailer.send_email(s, "bounced@example.com", "hi", "body")
        assert len(FakeSMTP.instances) == 1  # suppressed: nothing sent
    monkeypatch.setattr(settings, "smtp_host", "")
    with Session(engine) as s:
        with pytest.raises(MailNotConfigured):
            mailer.send_email(s, "ok2@example.com", "hi", "body")
