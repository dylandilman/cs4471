import os
from typing import Any, Dict
import requests

# Base URL for the registry, configurable via env var
REGISTRY_URL = os.getenv("REGISTRY_URL", "http://127.0.0.1:8000")


class RegistryClient:
    """
    Small client wrapper used by the dashboard to talk to the registry.
    The tests monkeypatch methods on THIS class:
      - get_services
      - get_health
      - get_info
    """

    def __init__(self, base_url: str | None = None, timeout: float = 2.0) -> None:
        self.base_url = (base_url or REGISTRY_URL).rstrip("/")
        self.timeout = timeout

    def _url(self, path: str) -> str:
        return f"{self.base_url}{path}"

    def get_services(self) -> Dict[str, Any]:
        """
        Return a dict that always has:
          - services: list
          - registry_available: bool
          - registry_url: str
        The tests will monkeypatch this method and ignore the real HTTP call.
        """
        try:
            resp = requests.get(self._url("/services"), timeout=self.timeout)
            resp.raise_for_status()
            raw = resp.json()

            # /services might return a list or a dict with "services"
            if isinstance(raw, list):
                services = raw
            else:
                services = raw.get("services", [])

            return {
                "services": services,
                "registry_available": True,
                "registry_url": self.base_url,
            }
        except Exception:
            # On error, just indicate registry is unavailable
            return {
                "services": [],
                "registry_available": False,
                "registry_url": self.base_url,
            }

    def get_health(self) -> Dict[str, Any]:
        """
        Wrap the /health endpoint.
        Tests monkeypatch this method, so shape must match:
          { "available": bool, "registry_url": str, "data": <json or None> }
        """
        try:
            resp = requests.get(self._url("/health"), timeout=self.timeout)
            resp.raise_for_status()
            return {
                "available": True,
                "registry_url": self.base_url,
                "data": resp.json(),
            }
        except Exception:
            return {
                "available": False,
                "registry_url": self.base_url,
                "data": None,
            }

    def get_info(self) -> Dict[str, Any]:
        """
        Fetch registry info (role, peer, TTL, etc.).

        We prefer the /registry-info endpoint. If that doesn't exist,
        we fall back to /info and then /health.
        """
        try:
            # Prefer the dedicated registry-info endpoint
            resp = requests.get(self._url("/registry-info"), timeout=self.timeout)

            if resp.status_code == 404:
                # Older / alternative implementations
                resp = requests.get(self._url("/info"), timeout=self.timeout)

            if resp.status_code == 404:
                # Last-resort: /health
                resp = requests.get(self._url("/health"), timeout=self.timeout)

            resp.raise_for_status()
            return {
                "available": True,
                "registry_url": self.base_url,
                "data": resp.json(),
            }
        except Exception:
            return {
                "available": False,
                "registry_url": self.base_url,
                "data": None,
            }

# ---- Module-level helpers (for simple usage in main.py) ----------------------

_default_client = RegistryClient()
dashboard_registry_client = _default_client


def get_services() -> Dict[str, Any]:
    """
    Convenience wrapper so main.py can do:
        from . import registry_client
        services_data = registry_client.get_services()
    """
    return _default_client.get_services()


def get_health() -> Dict[str, Any]:
    return _default_client.get_health()


def get_info() -> Dict[str, Any]:
    return _default_client.get_info()
