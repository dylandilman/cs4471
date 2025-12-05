import logging
from typing import Optional

import requests

from .config import REGISTRY_URL

logger = logging.getLogger("api_gateway.discovery")


class RegistryClient:
    """Client for interacting with the Service Registry."""

    def __init__(self, base_url: str = REGISTRY_URL):
        self.base_url = base_url

    def get_all_services(self) -> list[dict]:
        """
        Get all registered services from the registry.

        Returns:
            List of ServiceInstance dicts from GET /services
        """
        try:
            resp = requests.get(f"{self.base_url}/services", timeout=5)
            resp.raise_for_status()
            data = resp.json()
            return data.get("services", [])
        except requests.RequestException as e:
            logger.warning("Failed to fetch services from registry: %s", e)
            return []

    def get_services_by_name(self, name: str) -> list[dict]:
        """
        Get all instances of a specific service by name.

        Args:
            name: Service name (e.g., "sales-service")

        Returns:
            List of ServiceInstance dicts for that service
        """
        try:
            resp = requests.get(
                f"{self.base_url}/services",
                params={"name": name},
                timeout=5
            )
            resp.raise_for_status()
            data = resp.json()
            return data.get("services", [])
        except requests.RequestException as e:
            logger.warning("Failed to fetch service '%s' from registry: %s", name, e)
            return []

    def get_service_url(self, name: str) -> Optional[str]:
        """
        Get the URL of the first available instance of a service.

        This is a simple load balancing strategy (first available).
        Could be extended to round-robin, random, etc.

        Args:
            name: Service name

        Returns:
            Service URL or None if not found
        """
        instances = self.get_services_by_name(name)
        if instances:
            return str(instances[0].get("url", "")).rstrip("/")
        return None

    def is_healthy(self) -> bool:
        """Check if the registry is reachable."""
        try:
            resp = requests.get(f"{self.base_url}/health", timeout=3)
            return resp.status_code == 200
        except requests.RequestException:
            return False


# Singleton instance
registry_client = RegistryClient()
