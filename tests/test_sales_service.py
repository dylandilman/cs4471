import os
from fastapi.testclient import TestClient

# Ensure env vars are set before imports (registry integration)
os.environ.setdefault("REGISTRY_URL", "http://127.0.0.1:8000")
os.environ.setdefault("SERVICE_NAME", "sales-service")
os.environ.setdefault("SERVICE_URL", "http://127.0.0.1:8001")
# IMPORTANT: do NOT override DATABASE_URL here; let service use its default
# (usually sqlite:///./sales.db), and we'll initialize that DB.

from services.sales_service import main as sales_main  # noqa: E402
from services.sales_service import database as sales_db  # noqa: E402

# Initialize the sales database tables once for this test module
sales_db.init_db()

client = TestClient(sales_main.app)


def test_sales_health():
    resp = client.get("/health")
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "ok"


def test_create_and_list_sales(monkeypatch):
    # Stub inventory update so we don't need registry + inventory service running
    def fake_update_inventory_quantity(product_id: str, quantity_to_reduce: int):
        return True

    monkeypatch.setattr(
        sales_main,
        "update_inventory_quantity",
        fake_update_inventory_quantity,
    )

    sale_payload = {
        "product_id": "P123",
        "product_name": "Test Product",
        "quantity": 3,
        "unit_price": 10.0,
        # customer_id and notes are optional
    }

    # Create sale
    r1 = client.post("/sales", json=sale_payload)
    assert r1.status_code == 201
    created = r1.json()
    assert created["product_id"] == "P123"
    assert created["quantity"] == 3
    assert created["unit_price"] == 10.0
    assert "total_amount" in created
    assert "sale_date" in created

    # List sales
    r2 = client.get("/sales")
    assert r2.status_code == 200
    sales_list = r2.json()
    assert isinstance(sales_list, list)
    assert any(s["product_id"] == "P123" for s in sales_list)


def test_sales_summary_endpoint(monkeypatch):
    # Stub inventory again so we can create at least one sale
    def fake_update_inventory_quantity(product_id: str, quantity_to_reduce: int):
        return True

    monkeypatch.setattr(
        sales_main,
        "update_inventory_quantity",
        fake_update_inventory_quantity,
    )

    # Ensure there is at least one sale in the DB for the summary
    sale_payload = {
        "product_id": "P999",
        "product_name": "Summary Test Product",
        "quantity": 2,
        "unit_price": 15.0,
    }
    r_create = client.post("/sales", json=sale_payload)
    assert r_create.status_code == 201

    # Now call the summary endpoint
    resp = client.get("/sales/summary")
    assert resp.status_code == 200
    data = resp.json()

    # Summary model: total_sales, total_revenue, average_sale_amount
    assert "total_sales" in data
    assert "total_revenue" in data
    assert "average_sale_amount" in data
    assert data["total_sales"] >= 1
