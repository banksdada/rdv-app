"""Admin-area rectification: JWT admin access, staff booking visibility +
attendance, learning-resource uploads."""

import os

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
ADMIN_TOKEN = {"Authorization": "Bearer test-admin-token"}


def setup_module():
    init_db()


def setup_function():
    limiter._post_minutes.clear()
    limiter._daily_total = 0
    limiter._daily_date = ""


def ip(n):
    return {"X-Forwarded-For": f"198.51.109.{n}"}


def make_user(email, role, n, via_admin_token=False):
    if via_admin_token:
        r = client.post("/admin/users", headers={**ADMIN_TOKEN, **ip(n)}, json={"name": email.split("@")[0], "email": email, "password": "test-pass-123", "role": role})
        assert r.status_code == 201, r.text
        uid = r.json()["id"]
        login = client.post("/api/auth/login", headers=ip(n), json={"email": email, "password": "test-pass-123"})
        return uid, {"Authorization": f"Bearer {login.json()['access_token']}"}
    r = client.post("/api/auth/register", headers=ip(n), json={"name": email.split("@")[0], "email": email, "password": "test-pass-123", "role": role})
    assert r.status_code == 201, r.text
    return r.json()["user"]["id"], {"Authorization": f"Bearer {r.json()['access_token']}"}


def test_admin_jwt_satisfies_admin_endpoints():
    _, ah = make_user("area-admin@example.com", "admin", 1, via_admin_token=True)
    _, th = make_user("area-tutor@example.com", "tutor", 2, via_admin_token=True)
    _, sh = make_user("area-student@example.com", "student", 3)
    # Admin account JWT (no ADMIN_API_TOKEN) can use admin endpoints.
    assert client.get("/admin/users", headers=ah).status_code == 200
    assert client.get("/admin/orders", headers=ah).status_code == 200
    assert client.get("/admin/products", headers=ah).status_code == 200
    assert client.get("/admin/taster-requests", headers=ah).status_code == 200
    assert client.get("/admin/errors", headers=ah).status_code == 200
    assert client.get("/admin/settings/maintenance", headers=ah).status_code == 200
    # Tutor/student JWTs cannot.
    assert client.get("/admin/users", headers=th).status_code == 401
    assert client.get("/admin/users", headers=sh).status_code == 401
    # Token path still works.
    assert client.get("/admin/users", headers={**ADMIN_TOKEN, **ip(4)}).status_code == 200


def test_family_booking_visible_to_staff_and_attendance():
    student_id, sh = make_user("area-student2@example.com", "student", 5)
    _, th = make_user("area-tutor2@example.com", "tutor", 6, via_admin_token=True)
    _, ah = make_user("area-admin2@example.com", "admin", 7, via_admin_token=True)
    # Family books with NO tutor assigned (as the portal form does).
    r = client.post("/api/bookings", headers=sh, json={"student_id": student_id, "subject": "Maths", "starts_at": "2026-12-20T16:00:00Z", "duration_minutes": 60})
    assert r.status_code == 201, r.text
    bid = r.json()["id"]
    # Tutor and admin both see it in bookings/mine now.
    assert any(b["id"] == bid for b in client.get("/api/bookings/mine", headers=th).json())
    assert any(b["id"] == bid for b in client.get("/api/bookings/mine", headers=ah).json())
    # Tutor confirms, then marks attendance.
    r = client.patch(f"/api/bookings/{bid}", headers=th, json={"status": "confirmed", "meeting_link": "https://meet.google.com/zzz"})
    assert r.status_code == 200
    r = client.patch(f"/api/bookings/{bid}", headers=th, json={"status": "completed", "attendance": "late"})
    assert r.json()["attendance"] == "late"
    # Family still cannot set attendance.
    assert client.patch(f"/api/bookings/{bid}", headers=sh, json={"attendance": "attended"}).status_code == 403


def test_learning_resources_upload_list_download_delete(monkeypatch):
    monkeypatch.setattr(settings, "upload_dir", "/tmp/rdv-test-resources")
    _, th = make_user("res-tutor@example.com", "tutor", 8, via_admin_token=True)
    _, sh = make_user("res-student@example.com", "student", 9)
    # Student cannot upload.
    r = client.post("/api/resources", headers=sh, data={"title": "Nope"}, files={"file": ("a.pdf", b"%PDF-fake", "application/pdf")})
    assert r.status_code == 403
    # Tutor uploads a file.
    r = client.post("/api/resources", headers=th, data={"title": "Algebra worksheet", "subject": "Maths", "level": "GCSE"},
                    files={"file": ("worksheet.pdf", b"%PDF-fake-content", "application/pdf")})
    assert r.status_code == 201, r.text
    rid = r.json()["id"]
    assert r.json()["has_file"] is True
    # Visible to students; download works.
    items = client.get("/api/resources", headers=sh).json()
    assert any(x["id"] == rid for x in items)
    dl = client.get(f"/api/resources/{rid}/download", headers=sh)
    assert dl.status_code == 200 and dl.content == b"%PDF-fake-content"
    # Link-only resource also works; neither file nor url -> 422.
    r = client.post("/api/resources", headers=th, data={"title": "Link sheet", "url": "https://example.com/sheet"})
    assert r.status_code == 201 and r.json()["url"].startswith("https://")
    assert client.post("/api/resources", headers=th, data={"title": "Empty"}).status_code == 422
    # Owner deletes; student cannot delete tutor's.
    assert client.delete(f"/api/resources/{rid}", headers=sh).status_code == 404
    assert client.delete(f"/api/resources/{rid}", headers=th).status_code == 204
