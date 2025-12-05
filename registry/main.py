from typing import Optional

from fastapi import FastAPI, HTTPException, Query

from .config import (
    SERVICE_TTL_SECONDS,
    CLEANUP_INTERVAL_SECONDS,
    REGISTRY_ROLE,
    PEER_REGISTRY_URL,
    REPLICATION_ENABLED,
)
from .models import (
    ServiceRegistrationRequest,
    HeartbeatRequest,
    DeregisterRequest,
    ServiceInstance,
    ServicesResponse,
    HealthResponse,
    RegistryInfoResponse,
)
from .store import (
    register_instance,
    heartbeat_instance,
    deregister_instance,
    get_all_instances,
    get_instances_by_name,
    start_cleanup_thread,
)
from .replication import (
    replicate_register,
    replicate_heartbeat,
    replicate_deregister,
)

app = FastAPI(title="Service Registry")


@app.on_event("startup")
def _on_startup():
    # Start TTL cleanup
    start_cleanup_thread()
    print(
        f"[registry] Starting as {REGISTRY_ROLE.upper()} "
        f"(peer={PEER_REGISTRY_URL or 'none'}, "
        f"ttl={SERVICE_TTL_SECONDS}s, cleanup={CLEANUP_INTERVAL_SECONDS}s, "
        f"replication_enabled={REPLICATION_ENABLED})"
    )


# -----------------------------
# Endpoints
# -----------------------------


@app.post("/register", response_model=ServiceInstance)
def register_service(req: ServiceRegistrationRequest):
    """
    Called by microservices at startup.

    - Primary: writes locally, then best-effort replicates to Backup.
    - Backup: just writes locally.
    """
    inst = register_instance(req)

    # Best-effort replication (only does anything if REGISTRY_ROLE == "primary"
    # and PEER_REGISTRY_URL is set).
    replicate_register(inst)

    return inst


@app.post("/heartbeat", response_model=ServiceInstance)
def heartbeat(req: HeartbeatRequest):
    """
    Called periodically by microservices to keep their entry alive.
    """
    try:
        inst = heartbeat_instance(req.name, req.instance_id)
    except KeyError:
        raise HTTPException(status_code=404, detail="Instance not found")

    replicate_heartbeat(req)

    return inst


@app.post("/deregister")
def deregister(req: DeregisterRequest):
    """
    Called by microservices when shutting down gracefully.
    """
    ok = deregister_instance(req.name, req.instance_id)
    if not ok:
        raise HTTPException(status_code=404, detail="Instance not found")

    replicate_deregister(req)

    return {"status": "deregistered"}


@app.get("/services", response_model=ServicesResponse)
def list_services(name: Optional[str] = Query(default=None)):
    """
    Discovery endpoint.

    - No 'name' -> all active services.
    - name="sales-service" -> only sales-service instances.

    Used by:
      - API Gateway (dynamic routing)
      - Dashboard (show which services are live)
      - Other services (service-to-service discovery)
    """
    if name:
        services = get_instances_by_name(name)
    else:
        services = get_all_instances()
    return ServicesResponse(services=services)


@app.get("/health", response_model=HealthResponse)
def health():
    """
    Basic health check for registry; used by dashboard/observability,
    IBM Code Engine health probes, and for debugging.
    """
    total = len(get_all_instances())
    return HealthResponse(
        status="ok",
        role=REGISTRY_ROLE,
        total_services=total,
        config={
            "default_ttl_seconds": SERVICE_TTL_SECONDS,
            "cleanup_interval_seconds": CLEANUP_INTERVAL_SECONDS,
            "peer_registry_url": PEER_REGISTRY_URL or None,
            "replication_enabled": REPLICATION_ENABLED,
        },
    )


@app.get("/registry-info", response_model=RegistryInfoResponse)
def registry_info():
    """
    Extra introspection endpoint so Dylan (Dashboard) can show registry state
    and so you can easily debug primary/backup behavior.
    """
    return RegistryInfoResponse(
        role=REGISTRY_ROLE,
        peer_registry_url=PEER_REGISTRY_URL or None,
        replication_enabled=REPLICATION_ENABLED,
        config={
            "default_ttl_seconds": SERVICE_TTL_SECONDS,
            "cleanup_interval_seconds": CLEANUP_INTERVAL_SECONDS,
        },
    )
