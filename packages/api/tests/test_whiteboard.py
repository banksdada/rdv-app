"""Whiteboard sessions: staff start a shared Excalidraw room on a confirmed lesson."""

import os
import re

os.environ.setdefault("DATABASE_URL", "sqlite:///./test-rdv.db")
os.environ.setdefault("ADMIN_API_TOKEN", "test-admin-token")
os.environ.setdefault("EMAIL_DELIVERABILITY_CHECK", "false")
os.environ.setdefault("AUTH_SECRET", "test-auth-secret")

from fastapi.testclient import TestClient

from app.config import settings
from app.db import init_db
from app.main import app
from app.security import limiter

client = TestClient(app)
ADMIN = {"Authorization": "Bearer test-admin-token"}
PASSWORD = "test-pass-123"
BOARD = "https://board.example.com"
LINK = re.compile(r"^https://board\.example\.com/#room=[0-9a-f]{20},[A-Za-z0-9_-]{22}$")


def setup_module():
    init_db()
    limiter._post_minutes.clear()
    limiter._daily_total = 0
    limiter._daily_date = ""


import itertools
_ips = itertools.count(1)


def ip(n=None):
    return {"X-Forwarded-For": f"198.51.{121 + next(_ips) // 250}.{next(_ips) % 250 + 1}"} if n is None else {"X-Forwarded-For": f"198.51.120.{n}"}


def start(bid, headers=None):
    return client.post(f"/api/bookings/{bid}/whiteboard", headers={**(headers or {}), **ip()})


def make_user(email, role, n):
    if role in ("tutor", "admin"):
        r = client.post("/admin/users", headers={**ADMIN, **ip(n)}, json={"name": role, "email": email, "password": PASSWORD, "role": role})
        uid = r.json()["id"]
    else:
        r = client.post("/api/auth/register", headers=ip(n), json={"name": role, "email": email, "password": PASSWORD, "role": role})
        uid = r.json()["user"]["id"]
    assert r.status_code == 201, r.text
    token = client.post("/api/auth/login", headers=ip(n), json={"email": email, "password": PASSWORD}).json()["access_token"]
    return uid, {"Authorization": f"Bearer {token}"}


def lesson(tag, n, confirm=True):
    student_id, sh = make_user(f"wb-student-{tag}@example.com", "student", n)
    _, th = make_user(f"wb-tutor-{tag}@example.com", "tutor", n + 1)
    bid = client.post("/api/bookings", headers=sh, json={"student_id": student_id, "subject": "Maths", "starts_at": "2027-03-01T16:00:00Z"}).json()["id"]
    if confirm:
        assert client.patch(f"/api/bookings/{bid}", headers=th, json={"status": "confirmed", "meeting_link": "https://meet.google.com/abc-defg-hij"}).status_code == 200
    return bid, sh, th


def test_tutor_starts_board_and_family_sees_the_same_link(monkeypatch):
    monkeypatch.setattr(settings, "whiteboard_url", BOARD, raising=False)
    bid, sh, th = lesson("a", 1)
    assert not client.get("/api/bookings/mine", headers=sh).json()[0].get("whiteboard_link")

    r = start(bid, th)
    assert r.status_code == 200, r.text
    link = r.json()["whiteboard_link"]
    assert LINK.match(link), link

    again = start(bid, th).json()["whiteboard_link"]
    assert again == link  # same room all lesson, not a new one per click
    seen = [b for b in client.get("/api/bookings/mine", headers=sh).json() if b["id"] == bid][0]
    assert seen["whiteboard_link"] == link


def test_only_assigned_tutor_or_admin_can_start(monkeypatch):
    monkeypatch.setattr(settings, "whiteboard_url", BOARD, raising=False)
    bid, sh, th = lesson("b", 3)
    _, other_tutor = make_user("wb-tutor-other@example.com", "tutor", 5)
    _, admin = make_user("wb-admin@example.com", "admin", 6)
    _, parent = make_user("wb-parent@example.com", "parent", 7)
    url = f"/api/bookings/{bid}/whiteboard"
    assert client.post(url, headers=ip()).status_code == 401
    assert start(bid, sh).status_code == 403
    assert start(bid, parent).status_code == 403
    assert start(bid, other_tutor).status_code == 403
    assert start(bid, admin).status_code == 200


def test_board_needs_a_confirmed_lesson_and_a_configured_board(monkeypatch):
    bid, sh, th = lesson("c", 8, confirm=False)
    url = f"/api/bookings/{bid}/whiteboard"
    monkeypatch.setattr(settings, "whiteboard_url", BOARD, raising=False)
    assert start("missing", th).status_code == 404
    assert start(bid, th).status_code in (403, 409, 422)  # not confirmed
    client.patch(f"/api/bookings/{bid}", headers=th, json={"status": "confirmed"})
    monkeypatch.setattr(settings, "whiteboard_url", "", raising=False)
    assert start(bid, th).status_code == 503


def test_family_does_not_see_board_after_lesson_is_cancelled(monkeypatch):
    monkeypatch.setattr(settings, "whiteboard_url", BOARD, raising=False)
    bid, sh, th = lesson("d", 10)
    start(bid, th)
    client.patch(f"/api/bookings/{bid}", headers=th, json={"status": "cancelled"})
    seen = [b for b in client.get("/api/bookings/mine", headers=sh).json() if b["id"] == bid][0]
    assert not seen.get("whiteboard_link")
