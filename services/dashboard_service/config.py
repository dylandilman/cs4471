import os

# Primary registry URL
REGISTRY_URL = os.getenv("REGISTRY_URL", "http://127.0.0.1:8000").rstrip("/")

# Backup registry URL (optional)
BACKUP_REGISTRY_URL = os.getenv("BACKUP_REGISTRY_URL", "").rstrip("/")

# Dashboard refresh interval in seconds
REFRESH_INTERVAL_SECONDS = int(os.getenv("REFRESH_INTERVAL_SECONDS", "5"))

# Service registration (optional - dashboard can register itself)
SERVICE_NAME = os.getenv("SERVICE_NAME", "dashboard-service")
SERVICE_URL = os.getenv("SERVICE_URL", "http://127.0.0.1:8006")

# Request timeout for registry calls
REGISTRY_TIMEOUT_SECONDS = float(os.getenv("REGISTRY_TIMEOUT_SECONDS", "5.0"))
