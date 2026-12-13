"""Production first-admin bootstrap: creates once, idempotent, login works."""

import os

os.environ.setdefault("DATABASE_URL", "sqlite:///./test-rdv.db")
os.environ.setdefault("ADMIN_API_TOKEN", "test-admin-token")
os.environ.setdefault("EMAIL_DELIVERABILITY_CHECK", "false")
os.environ.setdefault("AUTH_SECRET", "test-auth-secret")

from fastapi.testclient import TestClient
from sqlmodel import Session

from app.bootstrap_admin import bootstrap_admin
from app.db import engine, init_db
from app.main import app
from app.security import limiter

client = TestClient(app)


def setup_module():
    init_db()
    limiter._post_minutes.clear()
    limiter._daily_total = 0
    limiter._daily_date = ""


def test_bootstrap_admin_idempotent_and_login():
    with Session(engine) as s:
        user, created = bootstrap_admin(s, "Boss@Example.COM", "boss-pass-123", "The Boss")
        assert created is True and user.email == "boss@example.com" and user.role == "admin"
        again, created2 = bootstrap_admin(s, "boss@example.com", "different-pass-9", "Changed")
        assert created2 is False and again.id == user.id and again.display_name == "The Boss"
    r = client.post("/api/auth/login", headers={"X-Forwarded-For": "198.51.108.1"},
                    json={"email": "boss@example.com", "password": "boss-pass-123"})
    assert r.status_code == 200, r.text
    assert r.json()["user"]["role"] == "admin"
    # The second (ignored) password must NOT work.
    r = client.post("/api/auth/login", headers={"X-Forwarded-For": "198.51.108.2"},
                    json={"email": "boss@example.com", "password": "different-pass-9"})
    assert r.status_code == 401
