import uuid
from fastapi.testclient import TestClient

from registry.main import app

client = TestClient(app)


def test_registry_health():
    resp = client.get("/health")
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "ok"
    assert "role" in data
    # config should contain at least default_ttl_seconds and cleanup_interval_seconds
    assert "config" in data
    assert "default_ttl_seconds" in data["config"]
    assert "cleanup_interval_seconds" in data["config"]


def test_register_heartbeat_and_deregister_flow():
    instance_id = f"test-instance-{uuid.uuid4()}"
    payload = {
        "name": "test-service",
        "instance_id": instance_id,
        "url": "http://127.0.0.1:9999",
        "tags": ["pytest"],
        "ttl": 5,
    }

    # Register
    r1 = client.post("/register", json=payload)
    assert r1.status_code == 200
    reg_data = r1.json()
    assert reg_data["name"] == "test-service"
    assert reg_data["instance_id"] == instance_id

    # Heartbeat
    r2 = client.post(
        "/heartbeat",
        json={"name": "test-service", "instance_id": instance_id},
    )
    assert r2.status_code == 200
    hb_data = r2.json()
    assert hb_data["instance_id"] == instance_id

    # Check appears in /services
    r3 = client.get("/services")
    assert r3.status_code == 200
    services_data = r3.json()
    names = [s["name"] for s in services_data.get("services", [])]
    assert "test-service" in names

    # Deregister
    r4 = client.post(
        "/deregister",
        json={"name": "test-service", "instance_id": instance_id},
    )
    assert r4.status_code == 200
    dereg_data = r4.json()
    # Actual registry returns {"status": "deregistered"}
    assert dereg_data.get("status") == "deregistered"

    # Confirm instance_id is gone from /services
    r5 = client.get("/services")
    assert r5.status_code == 200
    services_data2 = r5.json()
    all_instance_ids = [s["instance_id"] for s in services_data2.get("services", [])]
    assert instance_id not in all_instance_ids


def test_registry_info_endpoint():
    resp = client.get("/registry-info")
    assert resp.status_code == 200
    info = resp.json()

    # Shape: { role, peer_registry_url, replication_enabled, config: {...} }
    assert "role" in info
    assert "peer_registry_url" in info
    assert "replication_enabled" in info
    assert "config" in info

    # Config should contain TTL and cleanup interval according to implementation
    cfg = info["config"]
    assert "default_ttl_seconds" in cfg
    assert "cleanup_interval_seconds" in cfg
