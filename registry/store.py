import threading
import time
from datetime import datetime, timedelta
from typing import Dict, List

from uuid import uuid4

from .config import SERVICE_TTL_SECONDS, CLEANUP_INTERVAL_SECONDS
from .models import (
    ServiceRegistrationRequest,
    ServiceInstance,
)

# services[name][instance_id] -> ServiceInstance
_SERVICES: Dict[str, Dict[str, ServiceInstance]] = {}
_LOCK = threading.Lock()

_cleanup_thread_started = False


def _now_utc() -> datetime:
    return datetime.utcnow()


def register_instance(req: ServiceRegistrationRequest) -> ServiceInstance:
    """Create or update a service instance in the registry."""
    instance_id = req.instance_id or f"{req.name}-{uuid4().hex[:8]}"
    ttl = req.ttl or SERVICE_TTL_SECONDS
    now = _now_utc()
    expires_at = now + timedelta(seconds=ttl)

    inst = ServiceInstance(
        name=req.name,
        instance_id=instance_id,
        url=req.url,
        tags=req.tags or [],
        ttl=ttl,
        last_heartbeat=now,
        expires_at=expires_at,
    )

    with _LOCK:
        by_name = _SERVICES.setdefault(req.name, {})
        by_name[instance_id] = inst

    return inst


def heartbeat_instance(name: str, instance_id: str) -> ServiceInstance:
    """Refresh last_heartbeat and expires_at for an instance."""
    now = _now_utc()
    with _LOCK:
        if name not in _SERVICES or instance_id not in _SERVICES[name]:
            raise KeyError("instance not found")

        inst = _SERVICES[name][instance_id]
        ttl = inst.ttl
        updated = inst.model_copy(
            update={
                "last_heartbeat": now,
                "expires_at": now + timedelta(seconds=ttl),
            }
        )
        _SERVICES[name][instance_id] = updated
        return updated


def deregister_instance(name: str, instance_id: str) -> bool:
    """Remove a specific instance from the registry."""
    with _LOCK:
        if name not in _SERVICES or instance_id not in _SERVICES[name]:
            return False
        del _SERVICES[name][instance_id]
        if not _SERVICES[name]:
            del _SERVICES[name]
        return True


def get_all_instances() -> List[ServiceInstance]:
    """Return all active service instances."""
    with _LOCK:
        return [
            inst for by_name in _SERVICES.values() for inst in by_name.values()
        ]


def get_instances_by_name(name: str) -> List[ServiceInstance]:
    """Return all active instances for a given service name."""
    with _LOCK:
        if name not in _SERVICES:
            return []
        return list(_SERVICES[name].values())


def _remove_expired() -> int:
    """Remove instances whose expires_at <= now. Returns number removed."""
    now = _now_utc()
    removed = 0
    with _LOCK:
        for name in list(_SERVICES.keys()):
            by_name = _SERVICES[name]
            for instance_id in list(by_name.keys()):
                inst = by_name[instance_id]
                if inst.expires_at <= now:
                    del by_name[instance_id]
                    removed += 1
            if not by_name:
                del _SERVICES[name]
    return removed


def _cleanup_loop():
    """Background loop to periodically remove expired services."""
    while True:
        try:
            removed = _remove_expired()
            if removed > 0:
                print(f"[registry] Cleanup removed {removed} expired instances")
        except Exception as e:
            print(f"[registry] Cleanup error: {e}")
        time.sleep(CLEANUP_INTERVAL_SECONDS)


def start_cleanup_thread():
    """Start TTL cleanup loop exactly once."""
    global _cleanup_thread_started
    if _cleanup_thread_started:
        return
    _cleanup_thread_started = True

    thread = threading.Thread(target=_cleanup_loop, daemon=True)
    thread.start()
    print(
        f"[registry] TTL cleanup started (TTL={SERVICE_TTL_SECONDS}s, "
        f"interval={CLEANUP_INTERVAL_SECONDS}s)"
    )
