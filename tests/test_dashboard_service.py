import os
import pytest
from fastapi.testclient import TestClient

# Make sure REGISTRY_URL is set before imports
os.environ.setdefault("REGISTRY_URL", "http://127.0.0.1:8000")

from services.dashboard_service.main import app  # noqa: E402
from services.dashboard_service import registry_client  # noqa: E402

client = TestClient(app)


def test_health():
    """Dashboard /health should respond 200 and basic structure."""
    resp = client.get("/health")
    assert resp.status_code == 200
    data = resp.json()
    assert "status" in data
    assert data["status"] in ("ok", "degraded")


def test_dashboard_index_page_renders():
    """Root HTML page should render without error."""
    resp = client.get("/")
    assert resp.status_code == 200
    # Basic sanity checks: HTML content
    assert "text/html" in resp.headers.get("content-type", "").lower()
    # Optional: look for a keyword used in your template
    body = resp.text.lower()
    assert "dashboard" in body or "services" in body


def test_dashboard_status_uses_registry_client(monkeypatch):
    """
    Test /api/status by monkeypatching the dashboard_registry_client singleton.

    We fake:
      - get_services
      - get_health
      - get_info

    and verify that /api/status returns a combined response using those values.
    """

    def fake_get_services():
        return {
            "services": [
                {
                    "name": "sales-service",
                    "instance_id": "sales-1",
                    "url": "http://127.0.0.1:8001",
                    "tags": ["test"],
                }
            ],
            "registry_available": True,
            "registry_url": "http://127.0.0.1:8000",
        }

    def fake_get_health():
        return {
            "available": True,
            "registry_url": "http://127.0.0.1:8000",
            "data": {"status": "ok"},
        }

    def fake_get_info():
        return {
            "available": True,
            "registry_url": "http://127.0.0.1:8000",
            "data": {
                "role": "primary",
                "peer_url": "http://127.0.0.1:9000",
                "ttl_seconds": 10,
            },
        }

    # IMPORTANT: patch the singleton instance that main.py actually uses
    monkeypatch.setattr(
        registry_client.dashboard_registry_client,
        "get_services",
        lambda: fake_get_services(),
    )
    monkeypatch.setattr(
        registry_client.dashboard_registry_client,
        "get_health",
        lambda: fake_get_health(),
    )
    monkeypatch.setattr(
        registry_client.dashboard_registry_client,
        "get_info",
        lambda: fake_get_info(),
    )

    resp = client.get("/api/status")
    assert resp.status_code == 200
    data = resp.json()

    # Check that all pieces from our fakes are propagated
    assert "services_data" in data
    assert "registry_health" in data
    assert "registry_info" in data

    # Services
    services_data = data["services_data"]
    assert services_data["registry_available"] is True
    assert services_data["registry_url"] == "http://127.0.0.1:8000"
    assert len(services_data["services"]) == 1
    assert services_data["services"][0]["name"] == "sales-service"

    # Health
    health = data["registry_health"]
    assert health["available"] is True
    assert health["registry_url"] == "http://127.0.0.1:8000"
    assert health["data"]["status"] == "ok"

    # Info
    info = data["registry_info"]
    assert info["available"] is True
    assert info["registry_url"] == "http://127.0.0.1:8000"
    assert info["data"]["role"] == "primary"
    assert info["data"]["peer_url"] == "http://127.0.0.1:9000"
    assert info["data"]["ttl_seconds"] == 10


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
