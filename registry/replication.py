import logging
from typing import Optional

import requests

from .config import (
    REPLICATION_ENABLED,
    PEER_REGISTRY_URL,
    REPLICATION_TIMEOUT_SECONDS,
    REGISTRY_ROLE,
)
from .models import (
    ServiceInstance,
    HeartbeatRequest,
    DeregisterRequest,
)

logger = logging.getLogger("registry.replication")


def _post(path: str, payload: dict) -> None:
    """Best-effort POST to the peer registry."""
    if not REPLICATION_ENABLED or not PEER_REGISTRY_URL:
        return

    url = f"{PEER_REGISTRY_URL}{path}"
    try:
        resp = requests.post(url, json=payload, timeout=REPLICATION_TIMEOUT_SECONDS)
        if resp.status_code >= 400:
            logger.warning(
                "Replication POST %s failed with status %s: %s",
                url,
                resp.status_code,
                resp.text,
            )
    except Exception as e:
        logger.warning("Replication POST %s failed: %s", url, e)


def replicate_register(inst: ServiceInstance) -> None:
    """
    Replicate a registration to the peer.

    We call the same public /register endpoint on the backup, but force
    the same instance_id and ttl so IDs match across registries.
    """
    if REGISTRY_ROLE != "primary":
        return

    payload = {
        "name": inst.name,
        "url": str(inst.url),
        "instance_id": inst.instance_id,
        "tags": inst.tags,
        "ttl": inst.ttl,
    }
    _post("/register", payload)


def replicate_heartbeat(req: HeartbeatRequest) -> None:
    """Replicate heartbeat to peer (best effort)."""
    if REGISTRY_ROLE != "primary":
        return

    payload = {
        "name": req.name,
        "instance_id": req.instance_id,
    }
    _post("/heartbeat", payload)


def replicate_deregister(req: DeregisterRequest) -> None:
    """Replicate deregistration to peer (best effort)."""
    if REGISTRY_ROLE != "primary":
        return

    payload = {
        "name": req.name,
        "instance_id": req.instance_id,
    }
    _post("/deregister", payload)
