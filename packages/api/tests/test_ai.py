"""Slice 5 — AI Study Assistant: auth, limits, unconfigured, mocked upstream."""

import os

os.environ.setdefault("DATABASE_URL", "sqlite:///./test-rdv.db")
os.environ.setdefault("ADMIN_API_TOKEN", "test-admin-token")
os.environ.setdefault("EMAIL_DELIVERABILITY_CHECK", "false")
os.environ.setdefault("AUTH_SECRET", "test-auth-secret")
os.environ.setdefault("AI_API_KEY", "test-key-not-real")

from fastapi.testclient import TestClient

import app.ai as ai_module
from app.config import settings
from app.db import init_db
from app.main import app
from app.security import limiter

client = TestClient(app)


def setup_module():
    init_db()
    limiter._post_minutes.clear()
    limiter._daily_total = 0
    limiter._daily_date = ""
    ai_module.ai_limiter.reset()


def login_user(email):
    r = client.post("/api/auth/register", headers={"X-Forwarded-For": "198.51.103.1"}, json={"name": "AI Tester", "email": email, "password": "test-pass-123", "role": "student"})
    assert r.status_code == 201, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


def test_anon_cannot_chat():
    r = client.post("/api/ai/chat", json={"messages": [{"role": "user", "content": "Explain fractions"}]})
    assert r.status_code == 401


def test_chat_happy_path_mocked(monkeypatch):
    ai_module.ai_limiter.reset()
    seen = {}

    def fake(messages):
        seen["messages"] = messages
        return "Step 1: think of sharing equally..."

    monkeypatch.setattr(ai_module, "chat_reply", fake)
    monkeypatch.setattr(settings, "ai_api_key", "test-key-not-real")
    headers = login_user("ai-student@example.com")
    r = client.post("/api/ai/chat", headers=headers, json={"messages": [{"role": "user", "content": "Explain fractions simply"}]})
    assert r.status_code == 200, r.text
    assert r.json()["reply"].startswith("Step 1")
    assert "AI-generated" in r.json()["disclaimer"]
    assert seen["messages"][0]["role"] == "user"


def test_unconfigured_key_gives_friendly_503(monkeypatch):
    monkeypatch.setattr(settings, "ai_api_key", "")
    headers = login_user("ai-student2@example.com")
    r = client.post("/api/ai/chat", headers=headers, json={"messages": [{"role": "user", "content": "hi"}]})
    assert r.status_code == 503
    assert "tutor" in r.json()["detail"].lower()


def test_per_user_and_daily_limits(monkeypatch):
    ai_module.ai_limiter.reset()
    monkeypatch.setattr(ai_module, "chat_reply", lambda messages: "ok")
    monkeypatch.setattr(settings, "ai_api_key", "test-key-not-real")
    monkeypatch.setattr(settings, "ai_per_user_per_minute", 2)
    headers = login_user("ai-student3@example.com")
    body = {"messages": [{"role": "user", "content": "q"}]}
    assert client.post("/api/ai/chat", headers=headers, json=body).status_code == 200
    assert client.post("/api/ai/chat", headers=headers, json=body).status_code == 200
    assert client.post("/api/ai/chat", headers=headers, json=body).status_code == 429
    # Daily hard cap.
    ai_module.ai_limiter.reset()
    monkeypatch.setattr(settings, "ai_daily_cap", 1)
    assert client.post("/api/ai/chat", headers=headers, json=body).status_code == 200
    assert client.post("/api/ai/chat", headers=headers, json=body).status_code == 429


def test_upstream_failure_is_generic_502(monkeypatch):
    ai_module.ai_limiter.reset()
    monkeypatch.setattr(settings, "ai_api_key", "test-key-not-real")

    def boom(messages):
        raise RuntimeError("provider secret detail")

    monkeypatch.setattr(ai_module, "chat_reply", boom)
    headers = login_user("ai-student4@example.com")
    r = client.post("/api/ai/chat", headers=headers, json={"messages": [{"role": "user", "content": "q"}]})
    assert r.status_code == 502
    assert "secret" not in r.text
