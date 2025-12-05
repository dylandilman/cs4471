import os
from fastapi.testclient import TestClient

os.environ.setdefault("REGISTRY_URL", "http://127.0.0.1:8000")
os.environ.setdefault("SERVICE_NAME", "alerts-service")
os.environ.setdefault("SERVICE_URL", "http://127.0.0.1:8004")

from services.alerts_service.main import app  # noqa: E402

client = TestClient(app)


def test_alerts_health():
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"


def test_create_and_list_alerts():
    payload = {
        "type": "LOW_STOCK",
        "message": "Item P123 is low",
        "severity": "warning",
    }

    r1 = client.post("/alerts", json=payload)
    assert r1.status_code in (200, 201)
    created = r1.json()
    assert created["type"] == "LOW_STOCK"

    r2 = client.get("/alerts")
    assert r2.status_code == 200
    alerts = r2.json()
    assert isinstance(alerts, list)
    assert any(a["type"] == "LOW_STOCK" for a in alerts)
