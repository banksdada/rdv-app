"""Slice 3 — profiles + bookings (spec §3.1, §6 partial)."""

import os

os.environ.setdefault("DATABASE_URL", "sqlite:///./test-rdv.db")
os.environ.setdefault("ADMIN_API_TOKEN", "test-admin-token")
os.environ.setdefault("EMAIL_DELIVERABILITY_CHECK", "false")
os.environ.setdefault("AUTH_SECRET", "test-auth-secret")

from fastapi.testclient import TestClient

from app.db import init_db
from app.main import app
from app.security import limiter

client = TestClient(app)
ADMIN = {"Authorization": "Bearer test-admin-token"}
WHEN = "2026-12-20T16:00:00Z"


def setup_module():
    init_db()
    limiter._post_minutes.clear()
    limiter._daily_total = 0
    limiter._daily_date = ""


def ip(n):
    return {"X-Forwarded-For": f"198.51.102.{n}"}


def make_user(email, role, n, via_admin=False):
    if via_admin:
        r = client.post("/admin/users", headers={**ADMIN, **ip(n)}, json={"name": email.split("@")[0], "email": email, "password": "test-pass-123", "role": role})
        assert r.status_code == 201, r.text
        uid = r.json()["id"]
    else:
        r = client.post("/api/auth/register", headers=ip(n), json={"name": email.split("@")[0], "email": email, "password": "test-pass-123", "role": role})
        assert r.status_code == 201, r.text
        uid = r.json()["user"]["id"]
    login = client.post("/api/auth/login", headers=ip(n), json={"email": email, "password": "test-pass-123"})
    assert login.status_code == 200, login.text
    return uid, {"Authorization": f"Bearer {login.json()['access_token']}"}


def test_profile_round_trip():
    _, sh = make_user("bk-student@example.com", "student", 1)
    r = client.get("/api/profile/me", headers=sh)
    assert r.status_code == 200 and r.json()["subjects"] == []
    r = client.put("/api/profile/me", headers=sh, json={"year_group": "Year 11", "subjects": ["Maths"], "target_grade": "8"})
    assert r.status_code == 200
    assert r.json()["year_group"] == "Year 11" and r.json()["subjects"] == ["Maths"]


def test_booking_lifecycle():
    student_id, sh = make_user("bk-student2@example.com", "student", 2)
    parent_id, ph = make_user("bk-parent@example.com", "parent", 3)
    tutor_id, th = make_user("bk-tutor@example.com", "tutor", 4, via_admin=True)
    other_id, oh = make_user("bk-other@example.com", "student", 5)

    link = client.post("/api/auth/link-student", headers=ph, json={"student_email": "bk-student2@example.com"})
    assert link.status_code == 200

    # Parent books for linked child.
    r = client.post("/api/bookings", headers=ph, json={"student_id": student_id, "tutor_id": tutor_id, "type": "one_to_one", "subject": "Maths", "starts_at": WHEN, "duration_minutes": 60})
    assert r.status_code == 201, r.text
    booking = r.json()
    assert booking["status"] == "requested" and booking["student_name"]

    # Parent cannot book for an unlinked student.
    r = client.post("/api/bookings", headers=ph, json={"student_id": other_id, "subject": "Maths", "starts_at": WHEN})
    assert r.status_code == 403

    # Tutor confirms with a Meet link; attendance later.
    r = client.patch(f"/api/bookings/{booking['id']}", headers=th, json={"status": "confirmed", "meeting_link": "https://meet.google.com/abc-defg-hij"})
    assert r.status_code == 200 and r.json()["status"] == "confirmed"
    r = client.patch(f"/api/bookings/{booking['id']}", headers=th, json={"status": "completed", "attendance": "attended"})
    assert r.status_code == 200 and r.json()["attendance"] == "attended"

    # Invalid attendance rejected.
    r = client.patch(f"/api/bookings/{booking['id']}", headers=th, json={"attendance": "sleepy"})
    assert r.status_code == 422

    # Student sees it in mine; parent sees it too; unrelated user cannot patch it.
    mine = client.get("/api/bookings/mine", headers=sh).json()
    assert any(b["id"] == booking["id"] for b in mine)
    assert client.patch(f"/api/bookings/{booking['id']}", headers=oh, json={"status": "cancelled"}).status_code == 403


def test_family_can_cancel_but_not_confirm():
    student_id, sh = make_user("bk-student3@example.com", "student", 6)
    r = client.post("/api/bookings", headers=sh, json={"student_id": student_id, "subject": "English", "starts_at": WHEN})
    assert r.status_code == 201
    bid = r.json()["id"]
    assert client.patch(f"/api/bookings/{bid}", headers=sh, json={"status": "confirmed"}).status_code == 403
    assert client.patch(f"/api/bookings/{bid}", headers=sh, json={"status": "cancelled"}).json()["status"] == "cancelled"
