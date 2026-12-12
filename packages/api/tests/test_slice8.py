"""Slice 8/9-lite/7-remainder: parent progress access, tutor dashboard APIs,
reminder emails, Stripe checkout + webhook."""

import os

os.environ.setdefault("DATABASE_URL", "sqlite:///./test-rdv.db")
os.environ.setdefault("ADMIN_API_TOKEN", "test-admin-token")
os.environ.setdefault("EMAIL_DELIVERABILITY_CHECK", "false")
os.environ.setdefault("AUTH_SECRET", "test-auth-secret")
os.environ.setdefault("CRON_SECRET", "test-cron-secret")
os.environ.setdefault("AI_API_KEY", "test-key-not-real")

from datetime import timedelta

from fastapi.testclient import TestClient
from sqlmodel import Session, select

import app.mailer as mailer
from app.config import settings
from app.db import engine, init_db
from app.main import app
from app.models import Booking, Order, Product, utcnow
from app.security import limiter
from app.seeds import seed_products

client = TestClient(app)
ADMIN = {"Authorization": "Bearer test-admin-token"}


def setup_module():
    init_db()
    with Session(engine) as s:
        seed_products(s)


def setup_function():
    limiter._post_minutes.clear()
    limiter._daily_total = 0
    limiter._daily_date = ""


def ip(n):
    return {"X-Forwarded-For": f"198.51.106.{n}"}


def make_user(email, role, n, via_admin=False):
    if via_admin:
        r = client.post("/admin/users", headers={**ADMIN, **ip(n)}, json={"name": email.split("@")[0], "email": email, "password": "test-pass-123", "role": role})
        assert r.status_code == 201, r.text
        uid = r.json()["id"]
        login = client.post("/api/auth/login", headers=ip(n), json={"email": email, "password": "test-pass-123"})
        return uid, {"Authorization": f"Bearer {login.json()['access_token']}"}
    r = client.post("/api/auth/register", headers=ip(n), json={"name": email.split("@")[0], "email": email, "password": "test-pass-123", "role": role})
    assert r.status_code == 201, r.text
    return r.json()["user"]["id"], {"Authorization": f"Bearer {r.json()['access_token']}"}


def test_parent_can_view_linked_child_progress_only():
    student_id, _ = make_user("s8-student@example.com", "student", 1)
    parent_id, ph = make_user("s8-parent@example.com", "parent", 2)
    stranger_id, sh = make_user("s8-stranger@example.com", "student", 3)
    # Tutor creates a question; student attempts it.
    tutor_id, th = make_user("s8-tutor@example.com", "tutor", 4, via_admin=True)
    q = client.post("/api/questions", headers=th, json={"subject": "Maths", "type": "short", "prompt": "2+2?", "answer": "4", "topic": "Addition"})
    assert q.status_code == 201, q.text
    client.post("/api/auth/link-student", headers=ph, json={"student_email": "s8-student@example.com"})
    # login as student to attempt (fresh token)
    login = client.post("/api/auth/login", headers=ip(1), json={"email": "s8-student@example.com", "password": "test-pass-123"}).json()
    sh_student = {"Authorization": f"Bearer {login['access_token']}"}
    client.post(f"/api/questions/{q.json()['id']}/attempts", headers=sh_student, json={"answer": "4"})
    # Parent (linked) sees progress; stranger student does not.
    assert client.get(f"/api/progress/{student_id}", headers=ph).json()["total_attempts"] == 1
    assert client.get(f"/api/progress/{student_id}", headers=sh).status_code == 403
    # Tutor students list includes the student with profile defaults.
    rows = client.get("/api/tutor/students", headers=th).json()
    assert any(r["id"] == student_id for r in rows)
    assert client.get("/api/tutor/students", headers=sh_student).status_code == 403


def test_reminders_run_sends_once(monkeypatch):
    student_id, sh = make_user("rem-student@example.com", "student", 5)
    tutor_id, th = make_user("rem-tutor@example.com", "tutor", 6, via_admin=True)
    soon = (utcnow() + timedelta(minutes=30)).isoformat()
    r = client.post("/api/bookings", headers=sh, json={"student_id": student_id, "tutor_id": tutor_id, "subject": "Maths", "starts_at": soon, "duration_minutes": 60})
    assert r.status_code == 201, r.text
    bid = r.json()["id"]
    client.patch(f"/api/bookings/{bid}", headers=th, json={"status": "confirmed", "meeting_link": "https://meet.google.com/x"})
    sent = []
    monkeypatch.setattr(mailer, "send_email", lambda session, to, subject, body: sent.append((to, subject)))
    monkeypatch.setattr(settings, "cron_secret", "test-cron-secret")
    # Wrong secret -> 401; missing config -> handled by settings above.
    assert client.post("/api/internal/reminders/run", headers={"X-Cron-Secret": "wrong"}).status_code == 401
    r = client.post("/api/internal/reminders/run", headers={"X-Cron-Secret": "test-cron-secret"})
    assert r.status_code == 200 and r.json()["sent"] == 1 and sent and sent[0][0] == "rem-student@example.com"
    # Second run: already reminded.
    r = client.post("/api/internal/reminders/run", headers={"X-Cron-Secret": "test-cron-secret"})
    assert r.json()["sent"] == 0


def test_stripe_checkout_and_webhook(monkeypatch):
    import stripe as stripe_module

    with Session(engine) as s:
        product = s.exec(select(Product).where(Product.active == True)).first()  # noqa: E712
    r = client.post("/api/orders", headers=ip(7), json={"name": "Stripe Buyer", "email": "stripe-buyer@example.com", "items": [{"product_id": product.id, "qty": 1}]})
    assert r.status_code == 201
    oid = r.json()["order"]["id"]

    # Unconfigured -> friendly 503 pointing at bank transfer.
    monkeypatch.setattr(settings, "stripe_secret_key", "")
    r = client.post(f"/api/orders/{oid}/checkout-session")
    assert r.status_code == 503 and "Bank transfer" in r.json()["detail"]

    class FakeSession:
        id = "cs_test_123"
        url = "https://checkout.stripe.test/pay"

    monkeypatch.setattr(settings, "stripe_secret_key", "sk_test_fake")
    monkeypatch.setattr(stripe_module.checkout.Session, "create", staticmethod(lambda **kw: FakeSession()))
    r = client.post(f"/api/orders/{oid}/checkout-session", headers={"Origin": "https://example.test"})
    assert r.status_code == 200 and r.json()["checkout_url"].startswith("https://checkout.stripe.test")

    # Webhook: bad signature 400; good signature marks paid.
    monkeypatch.setattr(settings, "stripe_webhook_secret", "whsec_test")
    import json as _json
    import time as _time

    payload = _json.dumps({
        "id": "evt_test", "type": "checkout.session.completed", "created": int(_time.time()),
        "data": {"object": {"id": "cs_test_123", "metadata": {"order_id": oid}}},
    }).encode()
    assert client.post("/api/stripe/webhook", content=payload, headers={"stripe-signature": "bad"}).status_code == 400
    import hashlib
    import hmac as _hmac2

    ts = str(int(_time.time()))
    signed = _hmac2.new(b"whsec_test", f"{ts}.".encode() + payload, hashlib.sha256).hexdigest()
    sig = f"t={ts},v1={signed}"
    r = client.post("/api/stripe/webhook", content=payload, headers={"stripe-signature": sig})
    assert r.status_code == 200, r.text
    with Session(engine) as s:
        order = s.get(Order, oid)
        assert order.status == "paid" and order.payment_method == "stripe"


def test_bulk_product_import_skips_duplicates():
    rows = [
        {"name": "Imported Guide A", "category": "Revision guide", "price_pence": 1111},
        {"name": "Imported Guide A", "category": "Revision guide", "price_pence": 2222},
        {"name": "Imported Guide B", "category": "Workbook", "price_pence": 3333},
    ]
    r = client.post("/admin/products/import", headers={**ADMIN, **ip(11)}, json={"products": rows})
    assert r.status_code == 200, r.text
    assert r.json() == {"created": 2, "skipped": 1}
    names = [p["name"] for p in client.get("/admin/products", headers={**ADMIN, **ip(11)}).json()]
    assert "Imported Guide A" in names and "Imported Guide B" in names
