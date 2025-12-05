## 1. Responsibilities

The Registry:

- Accepts **registrations** from microservices on startup.
- Receives **heartbeats** periodically to keep entries alive.
- Handles explicit **deregistration** when services shut down.
- Runs a **TTL cleanup loop** to remove dead/idle instances automatically.
- Exposes **discovery endpoints** so clients can find active services.
- Supports **Primary / Backup** deployment with best-effort replication:
  - Primary writes locally and forwards changes to Backup.
  - Backup keeps a synchronized copy of the registry state.

Owner: **Fayez** – Primary & Backup Registry, Discovery, and Cloud Deployment.

---

## 2. Files

```text
registry/
  __init__.py
  config.py       # Env-based configuration (role, TTL, peer URL, etc.)
  main.py         # FastAPI app + HTTP endpoints
  models.py       # Pydantic models for requests / responses
  replication.py  # Primary -> Backup replication logic
  store.py        # In-memory registry + TTL cleanup thread
  README.md       # This file
  to_run.txt      # Handy uvicorn commands
``````

## 3. Configuration (ENV Variables)

All config is via environment variables:

    REGISTRY_ROLE

        "primary" (default) or "backup".

    PEER_REGISTRY_URL

        Base URL of the peer registry (used by primary for replication).

        Example: http://backup-registry:8000

    SERVICE_TTL_SECONDS

        Time-to-live per service instance in seconds (default: 60).

    CLEANUP_INTERVAL_SECONDS

        How often the cleanup loop runs to remove expired instances (seconds, default: 30).

    REPLICATION_TIMEOUT_SECONDS

        HTTP timeout when the primary calls the backup (seconds, default: 2.0).

Dev single-node example

export REGISTRY_ROLE=primary
export SERVICE_TTL_SECONDS=60
export CLEANUP_INTERVAL_SECONDS=30

uvicorn registry.main:app --reload --port 8000


Primary / Backup example (later in Docker/Cloud)

Primary registry:
```
REGISTRY_ROLE=primary
PEER_REGISTRY_URL=http://backup-registry:8000
SERVICE_TTL_SECONDS=60
CLEANUP_INTERVAL_SECONDS=30
```
Backup registry:
```
REGISTRY_ROLE=backup
SERVICE_TTL_SECONDS=60
CLEANUP_INTERVAL_SECONDS=30
```


## 4. HTTP API - For Microservices (Sales, Inventory, Revenue, Alerts, Customer Behavior)

POST /register

Call this on startup
```
{
  "name": "sales-service",
  "url": "http://sales-service:8001",
  "instance_id": "sales-service-1",   // optional; registry generates one if omitted
  "tags": ["data", "sales"],
  "ttl": 60                           // optional override per instance (seconds)
}
```

RESPONSE EXAMPLE:

```
{
  "name": "sales-service",
  "instance_id": "sales-service-1",
  "url": "http://sales-service:8001",
  "tags": ["data", "sales"],
  "ttl": 60,
  "last_heartbeat": "2025-11-30T10:39:16.034354",
  "expires_at": "2025-11-30T10:40:16.034354"
}

```

POST /heartbeat

Call this periodically (e.g. every 10–30 seconds) to keep the instance alive.


```
{
  "name": "sales-service",
  "instance_id": "sales-service-1"
}
```


Response: same ServiceInstance shape as /register with updated timestamps.


POST /deregister

Call this on graceful shutdown (if the service has a shutdown hook)

Request body:

```
{
  "name": "sales-service",
  "instance_id": "sales-service-1"
}

```


Response:
```
{ "status": "deregistered" }
```


If the instance does not exist, the registry responds with 404.



## 5. HTTP API - FOR API GATEWAY, DASHBOARD, OBSERVABILITY

GET /services

List all active service instances across all service types

GET /services


RESPONSE EXAMPLE:

```
{
  "services": [
    {
      "name": "sales-service",
      "instance_id": "sales-service-1",
      "url": "http://sales-service:8001",
      "tags": ["data", "sales"],
      "ttl": 60,
      "last_heartbeat": "2025-11-30T10:39:16.034354",
      "expires_at": "2025-11-30T10:40:16.034354"
    },
    {
      "name": "revenue-service",
      "instance_id": "revenue-service-1",
      "url": "http://revenue-service:8002",
      "tags": ["analytics"],
      "ttl": 60,
      "last_heartbeat": "2025-11-30T10:40:01.000000",
      "expires_at": "2025-11-30T10:41:01.000000"
    }
  ]
}
```


GET /services?name=<service-name>


Filter by service name:

GET /services?name=sales-service


RESPONSE:

```
{
  "services": [
    {
      "name": "sales-service",
      "instance_id": "sales-service-1",
      "url": "http://sales-service:8001",
      "tags": ["data", "sales"],
      "ttl": 60,
      "last_heartbeat": "...",
      "expires_at": "..."
    }
  ]
}
```


API Gateway should use this to resolve logical service names (e.g. "sales-service") into actual URLs.



GET /health

Health check for Observability / cloud platform and for debugging

RESPONSE:

```
{
  "status": "ok",
  "role": "primary",
  "total_services": 3,
  "config": {
    "default_ttl_seconds": 60,
    "cleanup_interval_seconds": 30,
    "peer_registry_url": "http://backup-registry:8000",
    "replication_enabled": true
  }
}

```


GET /registry-info

EXTRA introspection for the DASHBOARD

GET /registry-info

RESPONSE:

```
{
  "role": "primary",
  "peer_registry_url": "http://backup-registry:8000",
  "replication_enabled": true,
  "config": {
    "default_ttl_seconds": 60,
    "cleanup_interval_seconds": 30
  }
}
```



## 6. Tests

Registry tests live in tests/test_registry.py


These tests cover:

    Register + list

    Heartbeat behaviour

    Deregister behaviour

    TTL cleanup loop (expired instances removed)

    /health endpoint

If you change registry behaviour, update these tests to match.



## 7. Integration Summary


Microservices (Whitney, Kibi):

    On startup:

        POST /register with { name, url, (optional) instance_id, tags, ttl }.

    While running:

        Periodic POST /heartbeat with { name, instance_id }.

    On shutdown (if possible):

        POST /deregister with { name, instance_id }.

API Gateway & Dashboard (Dylan):

    Use GET /services or GET /services?name=<name> to:

        Discover which services are active.

        Get URLs to route requests to.

    Use GET /health and GET /registry-info for:

        Monitoring, dashboards, and cloud health checks.

