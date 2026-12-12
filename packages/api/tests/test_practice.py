"""Slice 4 — question bank, practice attempts, progress."""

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


def setup_module():
    init_db()
    limiter._post_minutes.clear()
    limiter._daily_total = 0
    limiter._daily_date = ""


def ip(n):
    return {"X-Forwarded-For": f"198.51.104.{n}"}


def student(email, n):
    r = client.post("/api/auth/register", headers=ip(n), json={"name": "Prac", "email": email, "password": "test-pass-123", "role": "student"})
    assert r.status_code == 201, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


def make_question(qtype="mcq", answer="Paris", topic="Capitals", **kw):
    body = {"subject": "Geography", "level": "KS3", "topic": topic, "type": qtype, "prompt": "Capital of France?", "answer": answer, **kw}
    if qtype == "mcq":
        body.setdefault("options", ["Paris", "London", "Berlin"])
    r = client.post("/admin/questions", headers={**ADMIN, **ip(9)}, json=body)
    assert r.status_code == 201, r.text
    return r.json()


def test_question_validation():
    # MCQ without options / answer not in options -> 422
    r = client.post("/admin/questions", headers={**ADMIN, **ip(9)}, json={"subject": "X", "type": "mcq", "prompt": "?", "answer": "A"})
    assert r.status_code == 422
    r = client.post("/admin/questions", headers={**ADMIN, **ip(9)}, json={"subject": "X", "type": "mcq", "prompt": "?", "options": ["A", "B"], "answer": "C"})
    assert r.status_code == 422
    r = client.post("/admin/questions", headers={**ADMIN, **ip(9)}, json={"subject": "X", "level": "PhD", "type": "short", "prompt": "?", "answer": "A"})
    assert r.status_code == 422
    # admin auth required
    assert client.post("/admin/questions", json={"subject": "X", "type": "short", "prompt": "?", "answer": "A"}).status_code == 401


def test_practice_and_progress():
    q = make_question()
    short = make_question(qtype="short", answer="42", topic="Numbers", prompt="6 x 7 = ?")
    h = student("prac1@example.com", 1)
    # Anon cannot list.
    assert client.get("/api/questions").status_code == 401
    # Filter by topic.
    items = client.get("/api/questions?topic=Capitals", headers=h).json()
    assert len(items) == 1 and items[0]["id"] == q["id"]
    # Correct MCQ (case-insensitive normalisation) + wrong short answer.
    r = client.post(f"/api/questions/{q['id']}/attempts", headers=h, json={"answer": " paris "})
    assert r.status_code == 201 and r.json()["correct"] is True and r.json()["correct_answer"] == "Paris"
    r = client.post(f"/api/questions/{short['id']}/attempts", headers=h, json={"answer": "41"})
    assert r.json()["correct"] is False
    # Second weak attempt on Numbers topic, one more correct on Capitals for the trend.
    client.post(f"/api/questions/{short['id']}/attempts", headers=h, json={"answer": "40"})
    client.post(f"/api/questions/{q['id']}/attempts", headers=h, json={"answer": "Paris"})
    prog = client.get("/api/progress/me", headers=h).json()
    assert prog["total_attempts"] == 4 and prog["correct"] == 2
    assert prog["by_subject"]["Geography"]["accuracy"] == 0.5
    weak = prog["weak_topics"]
    assert weak and weak[0]["topic"] == "Numbers"


def test_admin_update_and_delete_question():
    q = make_question()
    r = client.patch(f"/admin/questions/{q['id']}", headers={**ADMIN, **ip(9)}, json={"active": False})
    assert r.status_code == 200 and r.json()["active"] is False
    h = student("prac2@example.com", 2)
    ids = [x["id"] for x in client.get("/api/questions", headers=h).json()]
    assert q["id"] not in ids  # inactive hidden from students
    assert client.delete(f"/admin/questions/{q['id']}", headers={**ADMIN, **ip(9)}).status_code == 204
    assert client.delete(f"/admin/questions/{q['id']}", headers={**ADMIN, **ip(9)}).status_code == 404
