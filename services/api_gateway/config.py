import os

# Registry URL for service discovery
REGISTRY_URL = os.getenv("REGISTRY_URL", "http://127.0.0.1:8000").rstrip("/")

# API Key for authentication (empty = disabled)
GATEWAY_API_KEY = os.getenv("GATEWAY_API_KEY", "")

# Rate limiting configuration
RATE_LIMIT_REQUESTS = int(os.getenv("RATE_LIMIT_REQUESTS", "100"))
RATE_LIMIT_WINDOW_SECONDS = int(os.getenv("RATE_LIMIT_WINDOW_SECONDS", "60"))

# Service registration
SERVICE_NAME = os.getenv("SERVICE_NAME", "api-gateway")
SERVICE_URL = os.getenv("SERVICE_URL", "http://127.0.0.1:8007")

# Request timeout for proxying
PROXY_TIMEOUT_SECONDS = float(os.getenv("PROXY_TIMEOUT_SECONDS", "10.0"))
