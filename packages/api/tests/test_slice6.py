"""Slice 6 — flashcards (spaced repetition), planner, AI marking."""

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
ADMIN = {"Authorization": "Bearer test-admin-token"}
PNG_1PX = bytes.fromhex(
    "89504e470d0a1a0a0000000d49484452000000010000000108060000001f15c489"
    "0000000a49444154789c6360000000020001e221bc330000000049454e44ae426082"
)


def setup_module():
    init_db()
    limiter._post_minutes.clear()
    limiter._daily_total = 0
    limiter._daily_date = ""
    ai_module.ai_limiter.reset()


def setup_function():
    # Each test starts with clean rate-limit buckets (shared testclient IP).
    limiter._post_minutes.clear()
    limiter._daily_total = 0
    limiter._daily_date = ""
    ai_module.ai_limiter.reset()


def ip(n):
    return {"X-Forwarded-For": f"198.51.105.{n}"}


def user(email, role, n, via_admin=False):
    if via_admin:
        r = client.post("/admin/users", headers={**ADMIN, **ip(n)}, json={"name": "U", "email": email, "password": "test-pass-123", "role": role})
        assert r.status_code == 201, r.text
    else:
        r = client.post("/api/auth/register", headers=ip(n), json={"name": "U", "email": email, "password": "test-pass-123", "role": role})
        assert r.status_code == 201, r.text
    return {"Authorization": f"Bearer {r.json().get('access_token') or client.post('/api/auth/login', headers=ip(n), json={'email': email, 'password': 'test-pass-123'}).json()['access_token']}"}


def test_flashcard_crud_and_scheduling():
    h = user("fc1@example.com", "student", 1)
    r = client.post("/api/flashcards", headers=h, json={"front": "What is 9 x 8?", "back": "72", "topic": "Times tables"})
    assert r.status_code == 201, r.text
    card = r.json()
    assert card["repetitions"] == 0
    due = client.get("/api/flashcards/due", headers=h).json()
    assert any(c["id"] == card["id"] for c in due)
    # Remember: interval grows, repetitions increment, no longer due today.
    r = client.post(f"/api/flashcards/{card['id']}/review", headers=h, json={"grade": "remember"})
    assert r.json()["repetitions"] == 1 and r.json()["interval_days"] == 1
    due_after = client.get("/api/flashcards/due", headers=h).json()
    assert all(c["id"] != card["id"] for c in due_after)
    # Again: resets.
    r = client.post(f"/api/flashcards/{card['id']}/review", headers=h, json={"grade": "again"})
    assert r.json()["repetitions"] == 0
    # Other users cannot touch it.
    h2 = user("fc2@example.com", "student", 2)
    assert client.post(f"/api/flashcards/{card['id']}/review", headers=h2, json={"grade": "again"}).status_code == 404
    assert client.delete(f"/api/flashcards/{card['id']}", headers=h).status_code == 204


def test_flashcard_ai_generation_requires_material(monkeypatch):
    ai_module.ai_limiter.reset()
    monkeypatch.setattr(settings, "ai_api_key", "test-key-not-real")
    monkeypatch.setattr(ai_module, "generate_flashcards", lambda topic, material: [{"front": "Q1", "back": "A1"}, {"front": "Q2", "back": "A2"}])
    h = user("fc3@example.com", "student", 3)
    r = client.post("/api/flashcards/generate", headers=h, json={"topic": "Cells", "material": "x" * 120})
    assert r.status_code == 201 and len(r.json()) == 2
    # Too-short material is rejected before any AI call.
    r = client.post("/api/flashcards/generate", headers=h, json={"topic": "Cells", "material": "short"})
    assert r.status_code == 422


def test_planner_generation_and_validation():
    h = user("pl1@example.com", "student", 4)
    r = client.post("/api/planner/generate", headers=h, json={"exam_date": "2020-01-01T09:00:00Z", "subjects": ["Maths"]})
    assert r.status_code == 422
    r = client.post("/api/planner/generate", headers=h, json={"exam_date": "2027-06-01T09:00:00Z", "subjects": ["Maths", "Biology"], "minutes_per_day": 60, "weak_topics": ["algebra"]})
    assert r.status_code == 200, r.text
    plan = r.json()["plan"]
    assert len(plan) > 100
    assert all(p["minutes"] == 60 for p in plan)
    latest = client.get("/api/planner/me", headers=h)
    assert latest.status_code == 200 and latest.json()["id"] == r.json()["id"]


def test_marking_upload_mocked_and_review_flow(monkeypatch):
    ai_module.ai_limiter.reset()
    monkeypatch.setattr(settings, "ai_api_key", "test-key-not-real")
    monkeypatch.setattr(settings, "upload_dir", "/tmp/rdv-test-uploads")
    monkeypatch.setattr(
        ai_module,
        "mark_answer_image",
        lambda uri, subject, question, max_marks: {
            "transcription": "x = 42", "score": 99, "summary": "Good method.", "strengths": "Correct substitution", "improvements": "Show units",
        },
    )
    h = user("mk1@example.com", "student", 5)
    r = client.post(
        "/api/marking",
        headers=h,
        files={"file": ("answer.png", PNG_1PX, "image/png")},
        data={"subject": "Maths", "question": "Solve 6x=252", "max_marks": "6"},
    )
    assert r.status_code == 201, r.text
    mark = r.json()
    assert mark["score"] == 6  # clamped to max_marks
    assert mark["status"] == "ai_done"
    # Wrong file type rejected.
    r = client.post("/api/marking", headers=h, files={"file": ("notes.txt", b"text", "text/plain")}, data={"subject": "Maths", "question": "q", "max_marks": "2"})
    assert r.status_code == 422
    # Student cannot tutor-review; tutor can.
    assert client.patch(f"/api/marking/{mark['id']}/review", headers=h, json={"tutor_note": "trying"}).status_code == 403
    th = user("mk-tutor@example.com", "tutor", 6, via_admin=True)
    r = client.patch(f"/api/marking/{mark['id']}/review", headers=th, json={"tutor_note": "Good — watch units next time."})
    assert r.status_code == 200 and r.json()["status"] == "reviewed"
    mine = client.get("/api/marking/mine", headers=h).json()
    assert any(m["id"] == mark["id"] for m in mine)
