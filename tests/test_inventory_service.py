import os
from fastapi.testclient import TestClient

# Make sure the inventory service uses an in-memory DB for tests
os.environ.setdefault("DATABASE_URL", "sqlite:///:memory:")

# Registry envs so the service boots cleanly without a real registry
os.environ.setdefault("REGISTRY_URL", "http://127.0.0.1:8000")
os.environ.setdefault("SERVICE_NAME", "inventory-service")
os.environ.setdefault("SERVICE_URL", "http://127.0.0.1:8002")

from services.inventory_service.main import app  # noqa: E402

client = TestClient(app)


def test_inventory_health():
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"


def test_create_and_list_items():
    item_payload = {
        "product_id": "P999",
        "product_name": "Test Item",
        "quantity": 10,
        "unit_price": 5.0,
    }

    r1 = client.post("/items", json=item_payload)
    assert r1.status_code in (200, 201)
    created = r1.json()
    assert created["product_id"] == "P999"
    assert created["quantity"] == 10

    r2 = client.get("/items")
    assert r2.status_code == 200
    items = r2.json()
    assert isinstance(items, list)
    assert any(i["product_id"] == "P999" for i in items)


def test_inventory_summary_endpoint():
    resp = client.get("/items/summary")
    assert resp.status_code == 200
    data = resp.json()
    # Just ensure some summary fields are present
    assert "total_items" in data or "total_quantity" in data
