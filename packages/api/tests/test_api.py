import os

os.environ.setdefault("DATABASE_URL", "sqlite:///./test-rdv.db")
os.environ.setdefault("ADMIN_API_TOKEN", "test-admin-token")
os.environ.setdefault("EMAIL_DELIVERABILITY_CHECK", "false")  # DNS in CI-less local runs; covered separately

from fastapi.testclient import TestClient
from sqlmodel import Session, select

from app.db import engine, init_db
from app.main import app
from app.models import Product, TasterRequest
from app.seeds import seed_products

client = TestClient(app)
ADMIN = {"Authorization": "Bearer test-admin-token"}


def setup_module():
    init_db()
    with Session(engine) as s:
        s.exec(select(TasterRequest))
        for row in s.exec(select(Product)).all():
            s.delete(row)
        for row in s.exec(select(TasterRequest)).all():
            s.delete(row)
        s.commit()
        seed_products(s)


def test_health():
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json() == {"status": "ok"}


def test_seed_is_idempotent():
    with Session(engine) as s:
        added = seed_products(s)
    assert added == 0


def test_public_products_seeded_active_and_ordered():
    r = client.get("/api/products")
    assert r.status_code == 200
    items = r.json()
    assert len(items) == 5
    assert [p["sort_order"] for p in items] == sorted(p["sort_order"] for p in items)
    assert all(p["active"] for p in items)
    assert all(len(p["id"]) == 32 for p in items)  # uuid hex, non-sequential


def test_taster_request_create_happy_path():
    r = client.post(
        "/api/taster-requests",
        json={
            "enquiry_type": "Taster session",
            "name": "Test Parent",
            "email": "parent@example.com",
            "year_group": "Year 11",
            "subjects": ["Maths"],
            "tuition_model": "One-to-one",
        },
    )
    assert r.status_code == 201
    body = r.json()
    assert body["status"] == "new"
    assert body["subjects"] == ["Maths"]


def test_taster_request_validation():
    # Missing year group and subjects (form rules) -> 422
    r = client.post("/api/taster-requests", json={"name": "X", "email": "x@example.com"})
    assert r.status_code == 422
    # Bad email -> 422
    r = client.post(
        "/api/taster-requests",
        json={"name": "X", "email": "not-an-email", "year_group": "Year 9", "subjects": ["English"]},
    )
    assert r.status_code == 422
    # Bad tuition model -> 422
    r = client.post(
        "/api/taster-requests",
        json={
            "name": "X",
            "email": "x@example.com",
            "year_group": "Year 9",
            "subjects": ["English"],
            "tuition_model": "Carrier pigeon",
        },
    )
    assert r.status_code == 422


def test_admin_requires_token():
    assert client.get("/admin/products").status_code == 401
    assert client.get("/admin/products", headers={"Authorization": "Bearer wrong"}).status_code == 401
    assert client.get("/admin/products", headers=ADMIN).status_code == 200


def test_admin_product_crud_and_public_visibility():
    r = client.post(
        "/admin/products",
        headers=ADMIN,
        json={"name": "Secret Draft", "category": "Workbook", "price_pence": 500, "active": False, "sort_order": 99},
    )
    assert r.status_code == 201
    pid = r.json()["id"]
    public_names = [p["name"] for p in client.get("/api/products").json()]
    assert "Secret Draft" not in public_names
    r = client.patch(f"/admin/products/{pid}", headers=ADMIN, json={"active": True})
    assert r.status_code == 200 and r.json()["active"] is True
    assert "Secret Draft" in [p["name"] for p in client.get("/api/products").json()]
    assert client.delete(f"/admin/products/{pid}", headers=ADMIN).status_code == 204
    assert client.delete(f"/admin/products/{pid}", headers=ADMIN).status_code == 404


def test_admin_taster_status_flow():
    listing = client.get("/admin/taster-requests", headers=ADMIN).json()
    assert len(listing) >= 1
    rid = listing[0]["id"]
    r = client.patch(f"/admin/taster-requests/{rid}", headers=ADMIN, json={"status": "booked"})
    assert r.status_code == 200 and r.json()["status"] == "booked"
    r = client.patch(f"/admin/taster-requests/{rid}", headers=ADMIN, json={"status": "bogus"})
    assert r.status_code == 422


def test_purge_demo_data_removes_only_seeds():
    # A real product added by admin must survive the purge.
    r = client.post(
        "/admin/products",
        headers=ADMIN,
        json={"name": "Real Product Keep Me", "category": "Workbook", "price_pence": 700, "sort_order": 50},
    )
    assert r.status_code == 201
    r = client.post("/admin/settings/purge-demo-data", headers=ADMIN)
    assert r.status_code == 200
    remaining = [p["name"] for p in client.get("/admin/products", headers=ADMIN).json()]
    assert "Real Product Keep Me" in remaining
    assert all("GCSE Maths Revision Guide" != name for name in remaining)
    # Public shop: demo rows gone, real one visible.
    public = [p["name"] for p in client.get("/api/products").json()]
    assert "Real Product Keep Me" in public
    assert "GCSE Maths Revision Guide" not in public
