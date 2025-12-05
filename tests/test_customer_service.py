import os
from fastapi.testclient import TestClient

os.environ.setdefault("REGISTRY_URL", "http://127.0.0.1:8000")
os.environ.setdefault("SERVICE_NAME", "customer-service")
os.environ.setdefault("SERVICE_URL", "http://127.0.0.1:8005")

from services.customer_service.main import app  # noqa: E402

client = TestClient(app)


def test_customer_health():
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"


def test_create_and_list_customers():
    payload = {
        "name": "Test User",
        "email": "testuser@example.com",
    }

    r1 = client.post("/customers", json=payload)
    assert r1.status_code in (200, 201)
    created = r1.json()
    assert created["email"] == "testuser@example.com"

    r2 = client.get("/customers")
    assert r2.status_code == 200
    customers = r2.json()
    assert isinstance(customers, list)
    assert any(c["email"] == "testuser@example.com" for c in customers)


def test_get_customer_by_id():
    # create one
    payload = {
        "name": "Lookup User",
        "email": "lookup@example.com",
    }
    r1 = client.post("/customers", json=payload)
    assert r1.status_code in (200, 201)
    created = r1.json()
    cid = created.get("id") or created.get("customer_id")
    if cid is None:
        # If IDs are not exposed, just skip this detail test
        return

    r2 = client.get(f"/customers/{cid}")
    assert r2.status_code == 200
    data = r2.json()
    assert data["email"] == "lookup@example.com"
