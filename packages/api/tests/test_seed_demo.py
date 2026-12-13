"""Demo seed: all four roles exist, content present, idempotent."""

import os

os.environ.setdefault("DATABASE_URL", "sqlite:///./test-rdv.db")
os.environ.setdefault("ADMIN_API_TOKEN", "test-admin-token")
os.environ.setdefault("EMAIL_DELIVERABILITY_CHECK", "false")
os.environ.setdefault("AUTH_SECRET", "test-auth-secret")

from fastapi.testclient import TestClient
from sqlmodel import Session, select

from app.db import engine, init_db
from app.main import app
from app.models import Booking, Flashcard, Question, User
from app.seed_demo import PASSWORD, seed_demo
from app.security import limiter

client = TestClient(app)


def setup_module():
    init_db()
    limiter._post_minutes.clear()
    limiter._daily_total = 0
    limiter._daily_date = ""


def test_seed_demo_creates_roles_and_content_idempotently():
    with Session(engine) as s:
        first = seed_demo(s)
        second = seed_demo(s)
    assert first["users"] >= 0 and second["users"] == 0
    assert second["questions"] == 0 and second["bookings"] == 0 and second["flashcards"] == 0

    roles = {}
    with Session(engine) as s:
        for user in s.exec(select(User)).all():
            roles[user.email] = user.role
    for role in ("student", "parent", "tutor", "admin"):
        assert roles[f"demo-{role}@example.com"] == role

    with Session(engine) as s:
        assert len(s.exec(select(Question)).all()) >= 8
        assert len(s.exec(select(Flashcard)).all()) >= 5
        assert len(s.exec(select(Booking)).all()) >= 3

    # Each demo account can actually log in with the documented password.
    for role in ("student", "parent", "tutor", "admin"):
        r = client.post(
            "/api/auth/login",
            headers={"X-Forwarded-For": f"198.51.107.{hash(role) % 200 + 1}"},
            json={"email": f"demo-{role}@example.com", "password": PASSWORD},
        )
        assert r.status_code == 200, (role, r.text)
        assert r.json()["user"]["role"] == role
