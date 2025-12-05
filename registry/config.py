import os

# "primary" or "backup"
REGISTRY_ROLE = os.getenv("REGISTRY_ROLE", "primary").strip().lower()
if REGISTRY_ROLE not in {"primary", "backup"}:
    REGISTRY_ROLE = "primary"

# URL of the peer registry (primary <-> backup)
# Example: http://registry-backup:8000
PEER_REGISTRY_URL = os.getenv("PEER_REGISTRY_URL", "").rstrip("/")

# Service TTL and cleanup cadence (seconds)
SERVICE_TTL_SECONDS = int(os.getenv("SERVICE_TTL_SECONDS", "60"))
CLEANUP_INTERVAL_SECONDS = int(os.getenv("CLEANUP_INTERVAL_SECONDS", "30"))

# Replication timeout (seconds)
REPLICATION_TIMEOUT_SECONDS = float(os.getenv("REPLICATION_TIMEOUT_SECONDS", "2.0"))

# We only replicate from a primary that knows its peer
REPLICATION_ENABLED = bool(PEER_REGISTRY_URL) and REGISTRY_ROLE == "primary"
