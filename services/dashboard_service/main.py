from typing import Any
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from .config import REFRESH_INTERVAL_SECONDS, SERVICE_NAME
from .registry_client import dashboard_registry_client

app = FastAPI(title="Dashboard Service")

# Set up templates and static files
BASE_DIR = Path(__file__).parent
templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))
app.mount("/static", StaticFiles(directory=str(BASE_DIR / "static")), name="static")


@app.get("/", response_class=HTMLResponse)
def dashboard(request: Request) -> HTMLResponse:
    """
    Render the main dashboard HTML page.

    The page uses JavaScript to fetch data from /api/status
    and auto-refreshes every REFRESH_INTERVAL_SECONDS.
    """
    return templates.TemplateResponse(
        "index.html",
        {
            "request": request,
            "refresh_interval": REFRESH_INTERVAL_SECONDS,
        }
    )


@app.get("/health")
def health() -> dict[str, Any]:
    """
    Dashboard service health check.

    Returns:
        Basic health status
    """
    return {
        "service": SERVICE_NAME,
        "status": "ok",
    }


@app.get("/api/services")
def api_services() -> dict[str, Any]:
    """
    Fetch active services from the registry.

    Returns:
        dict with:
            - services: list of service instances
            - registry_available: bool
            - registry_url: str or None
    """
    return dashboard_registry_client.get_services()


@app.get("/api/registry/health")
def api_registry_health() -> dict[str, Any]:
    """
    Fetch registry health status.

    Gracefully handles registry downtime.

    Returns:
        dict with:
            - available: bool
            - data: health data if available
            - error: error message if unavailable
    """
    return dashboard_registry_client.get_health()


@app.get("/api/registry/info")
def api_registry_info() -> dict[str, Any]:
    """
    Fetch registry configuration info (role, peer, TTL, etc.).

    Gracefully handles registry downtime.

    Returns:
        dict with:
            - available: bool
            - data: registry info if available
            - error: error message if unavailable
    """
    return dashboard_registry_client.get_info()


@app.get("/api/status")
def api_status() -> dict[str, Any]:
    """
    Combined system status endpoint.

    Aggregates:
        - Services from registry
        - Registry health
        - Registry info

    This is the primary endpoint used by the dashboard frontend
    for a single-request overview of the entire system.

    Returns:
        dict with all system status data
    """
    services_data = dashboard_registry_client.get_services()
    registry_health = dashboard_registry_client.get_health()
    registry_info = dashboard_registry_client.get_info()

    return {
        "services_data": services_data,
        "registry_health": registry_health,
        "registry_info": registry_info,
        "dashboard_service": SERVICE_NAME,
    }


@app.on_event("startup")
def on_startup() -> None:
    """Startup event handler."""
    print(f"[dashboard-service] Started and serving on /")
    print(f"[dashboard-service] Refresh interval: {REFRESH_INTERVAL_SECONDS}s")


@app.on_event("shutdown")
def on_shutdown() -> None:
    """Shutdown event handler."""
    print("[dashboard-service] Shutting down")
