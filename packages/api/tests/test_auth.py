"""Slice 2 — accounts & auth (spec §8)."""

import os

os.environ.setdefault("DATABASE_URL", "sqlite:///./test-rdv.db")
os.environ.setdefault("ADMIN_API_TOKEN", "test-admin-token")
os.environ.setdefault("EMAIL_DELIVERABILITY_CHECK", "false")
os.environ.setdefault("AUTH_SECRET", "test-auth-secret")

from fastapi.testclient import TestClient
from sqlmodel import Session, select

from app.db import init_db
from app.main import app
from app.models import PasswordResetToken, User
from app.security import limiter

client = TestClient(app)
ADMIN = {"Authorization": "Bearer test-admin-token"}


def setup_module():
    init_db()
    limiter._post_minutes.clear()
    limiter._daily_total = 0
    limiter._daily_date = ""


def ip(n: int) -> dict:
    return {"X-Forwarded-For": f"198.51.100.{n}"}


def register(email, role="student", password="correct-horse-1", headers=None):
    return client.post(
        "/api/auth/register",
        json={"name": "Test User", "email": email, "password": password, "role": role},
        headers=headers or ip(1),
    )


def test_register_login_me_flow():
    r = register("student1@example.com")
    assert r.status_code == 201
    token = r.json()["access_token"]
    assert r.json()["user"]["role"] == "student"
    me = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200 and me.json()["email"] == "student1@example.com"
    # Login again with the same credentials.
    r = client.post("/api/auth/login", json={"email": "student1@example.com", "password": "correct-horse-1"}, headers=ip(2))
    assert r.status_code == 200


def test_register_rejects_privileged_roles_and_duplicates():
    assert register("wannabe-admin@example.com", role="admin").status_code == 422
    assert register("wannabe-tutor@example.com", role="tutor").status_code == 422
    assert register("student1@example.com").status_code == 409


def test_wrong_password_and_lockout():
    for _ in range(5):
        r = client.post("/api/auth/login", json={"email": "student1@example.com", "password": "wrong-password"}, headers=ip(3))
        assert r.status_code == 401
    # Even the correct password is refused while locked.
    r = client.post("/api/auth/login", json={"email": "student1@example.com", "password": "correct-horse-1"}, headers=ip(3))
    assert r.status_code == 429
    # A different IP is unaffected.
    r = client.post("/api/auth/login", json={"email": "student1@example.com", "password": "correct-horse-1"}, headers=ip(4))
    assert r.status_code == 200


def test_me_requires_token():
    assert client.get("/api/auth/me").status_code == 401
    assert client.get("/api/auth/me", headers={"Authorization": "Bearer junk"}).status_code == 401


def test_forgot_and_reset_flow():
    # Unknown email: generic 200, no enumeration.
    r = client.post("/api/auth/forgot-password", json={"email": "ghost@example.com"}, headers=ip(5))
    assert r.status_code == 200 and r.json() == {"sent": True}
    r = client.post("/api/auth/forgot-password", json={"email": "student1@example.com"}, headers=ip(5))
    assert r.status_code == 200
    # The raw token is only in the (emailed) link; tests read the stored hash row
    # indirectly by re-requesting and using the JWT from a fresh login token is
    # wrong-type, so instead drive reset through the DB-stored row count/shape:
    with Session(client.app.state.db.engine) if hasattr(client.app.state, "db") else Session(__import__("app.db", fromlist=["engine"]).engine) as s:
        rows = s.exec(select(PasswordResetToken)).all()
        assert len(rows) >= 1
    # End-to-end reset is covered by minting via the app's own helper:
    from app.auth import make_reset_token, token_hash
    from app.db import engine
    from app.models import utcnow as _now
    with Session(engine) as s:
        user = s.exec(select(User).where(User.email == "student1@example.com")).first()
        token = make_reset_token(user)
        from datetime import timedelta

        s.add(PasswordResetToken(user_id=user.id, token_hash=token_hash(token), expires_at=_now() + timedelta(minutes=30)))
        s.commit()
    r = client.post("/api/auth/reset-password", json={"token": token, "password": "brand-new-pass-2"}, headers=ip(6))
    assert r.status_code == 200
    # Token is single-use.
    r = client.post("/api/auth/reset-password", json={"token": token, "password": "brand-new-pass-3"}, headers=ip(6))
    assert r.status_code == 401
    # Old password dead, new password works.
    assert client.post("/api/auth/login", json={"email": "student1@example.com", "password": "correct-horse-1"}, headers=ip(7)).status_code == 401
    assert client.post("/api/auth/login", json={"email": "student1@example.com", "password": "brand-new-pass-2"}, headers=ip(7)).status_code == 200


def test_parent_student_linking():
    parent = register("parent1@example.com", role="parent", headers=ip(8)).json()
    ph = {"Authorization": f"Bearer {parent['access_token']}"}
    # Parent links the student (by email), then lists them.
    r = client.post("/api/auth/link-student", json={"student_email": "student1@example.com"}, headers=ph)
    assert r.status_code == 200 and r.json()["linked"] is True
    kids = client.get("/api/auth/my-students", headers=ph)
    assert kids.status_code == 200 and [k["email"] for k in kids.json()] == ["student1@example.com"]
    # Idempotent re-link.
    assert client.post("/api/auth/link-student", json={"student_email": "student1@example.com"}, headers=ph).status_code == 200
    # Students cannot use parent endpoints.
    student = client.post("/api/auth/login", json={"email": "student1@example.com", "password": "brand-new-pass-2"}, headers=ip(9)).json()
    sh = {"Authorization": f"Bearer {student['access_token']}"}
    assert client.get("/api/auth/my-students", headers=sh).status_code == 403
    # Unknown student email -> 404.
    assert client.post("/api/auth/link-student", json={"student_email": "nobody@example.com"}, headers=ph).status_code == 404


def test_admin_creates_tutor_account():
    r = client.post(
        "/admin/users",
        headers={**ADMIN, **ip(10)},
        json={"name": "Tutor One", "email": "tutor1@example.com", "password": "tutor-pass-123", "role": "tutor"},
    )
    assert r.status_code == 201 and r.json()["role"] == "tutor"
    login = client.post("/api/auth/login", json={"email": "tutor1@example.com", "password": "tutor-pass-123"}, headers=ip(10))
    assert login.status_code == 200
    users = client.get("/admin/users", headers={**ADMIN, **ip(10)}).json()
    assert any(u["email"] == "tutor1@example.com" for u in users)
