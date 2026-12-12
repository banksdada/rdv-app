"""Bank-transfer orders: server-side pricing, admin confirm flow."""

import os

os.environ.setdefault("DATABASE_URL", "sqlite:///./test-rdv.db")
os.environ.setdefault("ADMIN_API_TOKEN", "test-admin-token")
os.environ.setdefault("EMAIL_DELIVERABILITY_CHECK", "false")
os.environ.setdefault("AUTH_SECRET", "test-auth-secret")

from fastapi.testclient import TestClient
from sqlmodel import Session, select

from app.config import settings
from app.db import engine, init_db
from app.main import app
from app.models import Order, Product
from app.security import limiter
from app.seeds import seed_products

client = TestClient(app)
ADMIN = {"Authorization": "Bearer test-admin-token"}


def setup_module():
    init_db()
    limiter._post_minutes.clear()
    limiter._daily_total = 0
    limiter._daily_date = ""
    with Session(engine) as s:
        seed_products(s)


def _product():
    with Session(engine) as s:
        return s.exec(select(Product).where(Product.active == True)).first()  # noqa: E712


def _order(ip="198.51.101.1"):
    p = _product()
    return client.post(
        "/api/orders",
        json={"name": "Buyer One", "email": "buyer1@example.com", "items": [{"product_id": p.id, "qty": 2}]},
        headers={"X-Forwarded-For": ip},
    ), p


def test_create_order_prices_from_database_and_instructions(monkeypatch):
    monkeypatch.setattr(settings, "bank_sort_code", "12-34-56")
    monkeypatch.setattr(settings, "bank_account_name", "RDV Tutors Ltd")
    monkeypatch.setattr(settings, "bank_account_number", "12345678")
    r, product = _order()
    assert r.status_code == 201
    body = r.json()
    order = body["order"]
    assert order["status"] == "awaiting_payment"
    assert order["payment_method"] == "bank_transfer"
    assert order["total_pence"] == product.price_pence * 2  # server price, qty 2
    assert order["reference"].startswith("RDV-")
    ins = body["payment_instructions"]
    assert ins["configured"] is True
    assert ins["sort_code"] == "12-34-56" and ins["account_number"] == "12345678"
    assert ins["reference"] == order["reference"] and ins["amount_pence"] == order["total_pence"]


def test_order_validation():
    p = _product()
    r = client.post("/api/orders", json={"name": "X", "email": "x@example.com", "items": []}, headers={"X-Forwarded-For": "198.51.101.2"})
    assert r.status_code == 422
    r = client.post("/api/orders", json={"name": "X", "email": "x@example.com", "items": [{"product_id": "nope", "qty": 1}]}, headers={"X-Forwarded-For": "198.51.101.2"})
    assert r.status_code == 404


def test_admin_confirm_payment_flow():
    r, _ = _order("198.51.101.3")
    oid = r.json()["order"]["id"]
    # unpaid -> fulfilled is not allowed
    bad = client.patch(f"/admin/orders/{oid}", headers=ADMIN, json={"status": "fulfilled"})
    assert bad.status_code == 422
    ok = client.patch(f"/admin/orders/{oid}", headers={**ADMIN, "X-Forwarded-For": "198.51.101.9"}, json={"status": "paid"})
    assert ok.status_code == 200 and ok.json()["status"] == "paid"
    ok = client.patch(f"/admin/orders/{oid}", headers={**ADMIN, "X-Forwarded-For": "198.51.101.9"}, json={"status": "fulfilled"})
    assert ok.status_code == 200 and ok.json()["status"] == "fulfilled"
    listing = client.get("/admin/orders?status=fulfilled", headers={**ADMIN, "X-Forwarded-For": "198.51.101.9"}).json()
    assert any(o["id"] == oid for o in listing)
    # admin auth still required
    assert client.get("/admin/orders").status_code == 401


def test_unconfigured_bank_details_say_so(monkeypatch):
    monkeypatch.setattr(settings, "bank_sort_code", "")
    monkeypatch.setattr(settings, "bank_account_number", "")
    r, _ = _order("198.51.101.4")
    ins = r.json()["payment_instructions"]
    assert ins["configured"] is False
    assert "email" in ins["note"].lower()
