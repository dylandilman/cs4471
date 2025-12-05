import os
from fastapi.testclient import TestClient

# Configure gateway env before import
os.environ.setdefault("REGISTRY_URL", "http://127.0.0.1:8000")
os.environ.setdefault("SERVICE_NAME", "api-gateway")
os.environ.setdefault("SERVICE_URL", "http://127.0.0.1:8007")
os.environ.setdefault("GATEWAY_API_KEY", "test-key")

from services.api_gateway.main import app  # noqa: E402
from services.api_gateway import discovery  # noqa: E402

client = TestClient(app)

API_KEY_HEADER = {"X-API-Key": os.environ["GATEWAY_API_KEY"]}


def test_gateway_health():
    resp = client.get("/health")
    assert resp.status_code == 200
    data = resp.json()
    assert data["service"] == "api-gateway"
    assert data["status"] == "ok"


def test_gateway_auth_required_for_services():
    # no key
    r1 = client.get("/services")
    assert r1.status_code == 401

    # wrong key
    r2 = client.get("/services", headers={"X-API-Key": "wrong"})
    assert r2.status_code == 401


def test_gateway_services_uses_registry(monkeypatch):
    def fake_get_all_services():
        return [
            {
                "name": "sales-service",
                "instance_id": "sales-1",
                "url": "http://127.0.0.1:8001",
                "tags": ["test"],
            }
        ]

    def fake_is_healthy():
        return True

    monkeypatch.setattr(discovery.RegistryClient, "get_all_services", lambda self: fake_get_all_services())
    monkeypatch.setattr(discovery.RegistryClient, "is_healthy", lambda self: fake_is_healthy())

    resp = client.get("/services", headers=API_KEY_HEADER)
    assert resp.status_code == 200
    data = resp.json()
    assert data["registry_available"] is True
    assert data["count"] >= 1
    assert any(s["name"] == "sales-service" for s in data["services"])


def test_gateway_aggregate_summary(monkeypatch):
    # fake registry & health checks
    def fake_get_all_services():
        return [
            {
                "name": "sales-service",
                "instance_id": "sales-1",
                "url": "http://127.0.0.1:8001",
                "tags": [],
            },
            {
                "name": "inventory-service",
                "instance_id": "inv-1",
                "url": "http://127.0.0.1:8002",
                "tags": [],
            },
        ]

    def fake_is_healthy():
        return True

    monkeypatch.setattr(discovery.RegistryClient, "get_all_services", lambda self: fake_get_all_services())
    monkeypatch.setattr(discovery.RegistryClient, "is_healthy", lambda self: fake_is_healthy())

    # monkeypatch requests used by the gateway health checks if needed
    # but for now we just expect the endpoint to return 200 and a structure
    resp = client.get("/aggregate/summary", headers=API_KEY_HEADER)
    assert resp.status_code == 200
    data = resp.json()
    assert data["registry_available"] is True
    assert data["total_services"] >= 2
    assert isinstance(data["services"], list)
