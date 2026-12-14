"""Admin fixes: unassigned lesson requests, enquiries for signed-in admin, password change/reset."""

import os

os.environ.setdefault("DATABASE_URL", "sqlite:///./test-rdv.db")
os.environ.setdefault("ADMIN_API_TOKEN", "test-admin-token")
os.environ.setdefault("EMAIL_DELIVERABILITY_CHECK", "false")
os.environ.setdefault("AUTH_SECRET", "test-auth-secret")

from fastapi.testclient import TestClient

from app import mailer
from app.config import settings
from app.db import init_db
from app.main import app
from app.security import limiter

client = TestClient(app)
ADMIN = {"Authorization": "Bearer test-admin-token"}
WHEN = "2027-01-05T16:00:00Z"
PASSWORD = "test-pass-123"


def setup_module():
    init_db()
    limiter._post_minutes.clear()
    limiter._daily_total = 0
    limiter._daily_date = ""


def ip(n):
    return {"X-Forwarded-For": f"198.51.110.{n}"}


def login(email, password=PASSWORD, n=1):
    return client.post("/api/auth/login", headers=ip(n), json={"email": email, "password": password})


def make_user(email, role, n):
    if role in ("tutor", "admin"):
        r = client.post("/admin/users", headers={**ADMIN, **ip(n)}, json={"name": role, "email": email, "password": PASSWORD, "role": role})
        uid = r.json()["id"]
    else:
        r = client.post("/api/auth/register", headers=ip(n), json={"name": role, "email": email, "password": PASSWORD, "role": role})
        uid = r.json()["user"]["id"]
    assert r.status_code == 201, r.text
    return uid, {"Authorization": f"Bearer {login(email, n=n).json()['access_token']}"}


def mine(headers):
    return [b["id"] for b in client.get("/api/bookings/mine", headers=headers).json()]


def test_unassigned_request_reaches_staff_and_is_claimed_on_confirm():
    student_id, sh = make_user("fx-student@example.com", "student", 1)
    _, ah = make_user("fx-admin@example.com", "admin", 2)
    _, t1 = make_user("fx-tutor1@example.com", "tutor", 3)
    _, t2 = make_user("fx-tutor2@example.com", "tutor", 4)
    bid = client.post("/api/bookings", headers=sh, json={"student_id": student_id, "subject": "Maths", "starts_at": WHEN}).json()["id"]

    assert bid in mine(ah)
    assert bid in mine(t1) and bid in mine(t2)

    r = client.patch(f"/api/bookings/{bid}", headers=t1, json={"status": "confirmed", "meeting_link": "https://meet.google.com/abc-defg-hij"})
    assert r.status_code == 200, r.text
    assert bid in mine(t1)
    assert bid not in mine(t2)
    assert bid in mine(ah)


def test_enquiries_are_visible_to_signed_in_admin_only():
    _, ah = make_user("fx-admin2@example.com", "admin", 5)
    _, th = make_user("fx-tutor3@example.com", "tutor", 6)
    _, ph = make_user("fx-parent@example.com", "parent", 7)
    r = client.post("/api/taster-requests", headers=ip(8), json={"name": "Enq Parent", "email": "fx-enq@example.com", "year_group": "Year 10", "subjects": ["Mathematics"]})
    assert r.status_code == 201, r.text
    eid = r.json()["id"]

    assert client.get("/api/enquiries").status_code == 401
    assert client.get("/api/enquiries", headers=ph).status_code == 403
    assert client.get("/api/enquiries", headers=th).status_code == 403
    assert eid in [e["id"] for e in client.get("/api/enquiries", headers=ah).json()]

    assert client.patch(f"/api/enquiries/{eid}", headers=ph, json={"status": "contacted"}).status_code == 403
    r = client.patch(f"/api/enquiries/{eid}", headers=ah, json={"status": "contacted"})
    assert r.status_code == 200 and r.json()["status"] == "contacted"
    assert client.patch(f"/api/enquiries/{eid}", headers=ah, json={"status": "nonsense"}).status_code == 422
    assert client.patch("/api/enquiries/missing", headers=ah, json={"status": "new"}).status_code == 404


def test_signed_in_user_can_change_password():
    _, h = make_user("fx-change@example.com", "student", 9)
    url = "/api/auth/change-password"
    body = {"current_password": PASSWORD, "new_password": "brand-new-pass-1"}
    assert client.post(url, json=body).status_code == 401
    assert client.post(url, headers=h, json={**body, "current_password": "wrong-pass-1"}).status_code == 400
    assert client.post(url, headers=h, json={**body, "new_password": "short"}).status_code == 422
    assert client.post(url, headers={**h, **ip(9)}, json=body).status_code == 200
    assert login("fx-change@example.com", n=10).status_code == 401
    assert login("fx-change@example.com", "brand-new-pass-1", n=10).status_code == 200


def test_change_password_locks_after_repeated_wrong_guesses():
    _, h = make_user("fx-guess@example.com", "student", 11)
    body = {"current_password": "wrong-pass-1", "new_password": "brand-new-pass-1"}
    for _ in range(5):
        client.post("/api/auth/change-password", headers={**h, **ip(11)}, json=body)
    r = client.post("/api/auth/change-password", headers={**h, **ip(11)}, json={**body, "current_password": PASSWORD})
    assert r.status_code == 429


def test_reset_email_contains_a_full_link(monkeypatch):
    make_user("fx-reset@example.com", "student", 12)
    sent = []
    monkeypatch.setattr(mailer, "send_email", lambda session, to, subject, body: sent.append(body))
    monkeypatch.setattr(settings, "public_url", "", raising=False)
    monkeypatch.setattr(settings, "cors_origins", "https://tutors.example.com/")
    client.post("/api/auth/forgot-password", headers=ip(13), json={"email": "fx-reset@example.com"})
    assert "https://tutors.example.com/reset-password?token=" in sent[-1]

    monkeypatch.setattr(settings, "public_url", "https://site.example.com", raising=False)
    client.post("/api/auth/forgot-password", headers=ip(14), json={"email": "fx-reset@example.com"})
    assert "https://site.example.com/reset-password?token=" in sent[-1]
