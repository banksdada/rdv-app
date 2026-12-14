"""Feedback fixes: password change/reset kill other sessions; enquiry alerts;
reset-email failures are logged (not silently swallowed)."""

import os

os.environ.setdefault("DATABASE_URL", "sqlite:///./test-rdv.db")
os.environ.setdefault("ADMIN_API_TOKEN", "test-admin-token")
os.environ.setdefault("EMAIL_DELIVERABILITY_CHECK", "false")
os.environ.setdefault("AUTH_SECRET", "test-auth-secret")

from datetime import timedelta

from fastapi.testclient import TestClient
from sqlmodel import Session, select

import app.mailer as mailer
from app.auth import make_reset_token, token_hash
from app.config import settings
from app.db import engine, init_db
from app.main import app
from app.models import ErrorLog, PasswordResetToken, User, utcnow
from app.security import limiter

client = TestClient(app)


def setup_module():
    init_db()


def setup_function():
    limiter._post_minutes.clear()
    limiter._daily_total = 0
    limiter._daily_date = ""


def ip(n):
    return {"X-Forwarded-For": f"198.51.110.{n}"}


def register(email, n):
    r = client.post("/api/auth/register", headers=ip(n), json={"name": "N", "email": email, "password": "first-pass-123", "role": "student"})
    assert r.status_code == 201, r.text
    return r.json()["access_token"]


def test_change_password_invalidates_other_sessions():
    token_a = register("sess1@example.com", 1)
    login = client.post("/api/auth/login", headers=ip(1), json={"email": "sess1@example.com", "password": "first-pass-123"})
    token_b = login.json()["access_token"]
    h_a = {"Authorization": f"Bearer {token_a}"}
    assert client.get("/api/auth/me", headers=h_a).status_code == 200
    r = client.post("/api/auth/change-password", headers=h_a, json={"current_password": "first-pass-123", "new_password": "second-pass-456"})
    assert r.status_code == 200, r.text
    # Both pre-change sessions are dead now.
    assert client.get("/api/auth/me", headers=h_a).status_code == 401
    assert client.get("/api/auth/me", headers={"Authorization": f"Bearer {token_b}"}).status_code == 401
    # New password works.
    r = client.post("/api/auth/login", headers=ip(1), json={"email": "sess1@example.com", "password": "second-pass-456"})
    assert r.status_code == 200


def test_reset_password_invalidates_sessions():
    token = register("sess2@example.com", 2)
    h = {"Authorization": f"Bearer {token}"}
    with Session(engine) as s:
        user = s.exec(select(User).where(User.email == "sess2@example.com")).first()
        raw = make_reset_token(user)
        s.add(PasswordResetToken(user_id=user.id, token_hash=token_hash(raw), expires_at=utcnow() + timedelta(minutes=30)))
        s.commit()
    r = client.post("/api/auth/reset-password", headers=ip(2), json={"token": raw, "password": "reset-pass-789"})
    assert r.status_code == 200, r.text
    assert client.get("/api/auth/me", headers=h).status_code == 401


def test_enquiry_sends_admin_notification(monkeypatch):
    sent = []
    monkeypatch.setattr(mailer, "send_email", lambda session, to, subject, body: sent.append((to, subject, body)))
    monkeypatch.setattr(settings, "admin_notify_email", "admin@rdvtutors.co.uk")
    r = client.post("/api/taster-requests", headers=ip(3), json={
        "name": "Notify Parent", "email": "notify-parent@example.com", "year_group": "Year 9",
        "subjects": ["Maths"], "enquiry_type": "Taster session",
    })
    assert r.status_code == 201, r.text
    assert len(sent) == 1
    to, subject, body = sent[0]
    assert to == "admin@rdvtutors.co.uk" and "enquiry" in subject.lower()
    assert "Notify Parent" in body and "Maths" in body


def test_enquiry_notification_failure_does_not_break_creation(monkeypatch):
    def boom(session, to, subject, body):
        raise RuntimeError("smtp down")

    monkeypatch.setattr(mailer, "send_email", boom)
    monkeypatch.setattr(settings, "admin_notify_email", "admin@rdvtutors.co.uk")
    r = client.post("/api/taster-requests", headers=ip(4), json={
        "name": "Unlucky Parent", "email": "unlucky@example.com", "year_group": "Year 7", "subjects": ["English"],
    })
    assert r.status_code == 201, r.text
    with Session(engine) as s:
        rows = s.exec(select(ErrorLog).where(ErrorLog.path == "/api/taster-requests")).all()
    assert any("enquiry notification email failed" in row.detail for row in rows)


def test_reset_email_failure_is_logged_not_silent(monkeypatch):
    register("sess3@example.com", 5)
    monkeypatch.setattr(settings, "smtp_host", "")
    # Real mailer raises MailNotConfigured when SMTP is unset.
    r = client.post("/api/auth/forgot-password", headers=ip(5), json={"email": "sess3@example.com"})
    assert r.status_code == 200 and r.json() == {"sent": True}  # still generic for callers
    with Session(engine) as s:
        rows = s.exec(select(ErrorLog).where(ErrorLog.path == "/api/auth/forgot-password")).all()
    assert any("reset email not sent" in row.detail for row in rows)


def test_smtp_error_diagnosis():
    import smtplib

    from app.mailer import describe_smtp_error

    exc = smtplib.SMTPRecipientsRefused({"bankoledada@gmail.com": (530, b"Authentication required")})
    msg = describe_smtp_error(exc)
    assert "530" in msg and "SMTP_USER" in msg

    exc2 = smtplib.SMTPAuthenticationError(535, b"5.7.8 Bad credentials")
    msg2 = describe_smtp_error(exc2)
    assert "535" in msg2 and "App Password" in msg2


def test_smtp_user_without_password_is_clear_error(monkeypatch):
    from app.mailer import MailNotConfigured, send_email

    monkeypatch.setattr(settings, "smtp_host", "smtp.gmail.com")
    monkeypatch.setattr(settings, "smtp_user", "someone@gmail.com")
    monkeypatch.setattr(settings, "smtp_password", "")
    with Session(engine) as s:
        try:
            send_email(s, "x@example.com", "t", "b")
            raise AssertionError("expected MailNotConfigured")
        except MailNotConfigured as exc:
            assert "SMTP_PASSWORD is empty" in str(exc)
