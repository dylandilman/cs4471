import os
from fastapi.testclient import TestClient

os.environ.setdefault("REGISTRY_URL", "http://127.0.0.1:8000")
os.environ.setdefault("SERVICE_NAME", "revenue-service")
os.environ.setdefault("SERVICE_URL", "http://127.0.0.1:8003")

from services.revenue_service.main import app  # noqa: E402

client = TestClient(app)


def test_revenue_health():
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"


def test_add_revenue_and_total():
    payload = {"amount": 50.0, "source": "unit-test"}
    r1 = client.post("/revenue", json=payload)
    assert r1.status_code in (200, 201)

    r2 = client.get("/revenue/total")
    assert r2.status_code == 200
    data = r2.json()
    # It should at least return a numeric total
    total = data.get("total") or data.get("total_revenue")
    assert isinstance(total, (int, float))


def test_list_revenue_events():
    resp = client.get("/revenue/events")
    assert resp.status_code == 200
    events = resp.json()
    assert isinstance(events, list)
