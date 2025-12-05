# Dynamic Revenue Analytics Platform

A microservices-based **Dynamic Revenue Analytics Platform** built with **FastAPI**, featuring:

- A **Service Registry** with primary/backup roles, TTL, and replication
- Five core **business microservices**:
  - `sales-service`
  - `inventory-service`
  - `revenue-service`
  - `alerts-service`
  - `customer-service`
- A **Dashboard Service** that visualizes registry status and active services
- An **API Gateway** with API-key auth, rate limiting, proxying, and aggregate health

The system is designed for **independent deployment**, **dynamic service discovery**, and **cloud-readiness** (e.g., IBM Cloud Code Engine containers).

---

## 1. Architecture Overview

**Core ideas:**

- **Service Registry**
  - Central directory for all services
  - Services **register**, send **heartbeats**, and **deregister**
  - TTL + background cleanup to remove dead instances
  - Primary/backup registry support via simple replication

- **Microservices (DB per Service)**
  - Each service owns its own data:
    - Sales & Inventory → SQLite + SQLAlchemy ORM
    - Revenue, Alerts, Customers → in-memory stores (easily made persistent)
  - Communication via HTTP/REST and **registry-based discovery**
  - No hard-coded service URLs

- **Dashboard Service**
  - Uses the registry to show:
    - Registry health and role
    - List of all registered services and instances
  - Simple HTML + Jinja2 + CSS frontend

- **API Gateway**
  - Single entry point for external clients
  - API key authentication (via `X-API-Key`)
  - In-memory rate limiting (per client IP)
  - Proxy to any registered service by name
  - Aggregated health & status across all services

The architecture follows common microservices and service discovery practices (e.g., registry, DB per service, lightweight HTTP APIs).  

---

## 2. Repository Layout (High Level)

```text
dynamic-revenue-platform/
├── registry/
│   ├── main.py           # FastAPI app for the registry
│   ├── store.py          # In-memory service store + TTL
│   ├── replication.py    # Primary/backup replication logic
│   ├── config.py         # Registry configuration (env vars)
│   └── README.md         # Registry-specific notes
│
├── services/
│   ├── sales_service/
│   │   ├── main.py       # Sales API
│   │   ├── models.py     # SQLAlchemy models
│   │   └── database.py   # SQLite DB config
│   ├── inventory_service/
│   │   ├── main.py
│   │   ├── models.py
│   │   └── database.py
│   ├── revenue_service/
│   │   └── main.py
│   ├── alerts_service/
│   │   └── main.py
│   ├── customer_service/
│   │   └── main.py
│   ├── dashboard_service/
│   │   ├── main.py
│   │   ├── config.py
│   │   ├── registry_client.py
│   │   ├── templates/
│   │   │   ├── base.html
│   │   │   └── index.html
│   │   └── static/
│   │       └── style.css
│   └── api_gateway/
│       ├── main.py
│       ├── config.py
│       ├── auth.py
│       ├── discovery.py
│       └── rate_limit.py
│
├── tests/
│   ├── test_registry.py
│   ├── test_sales_service.py
│   ├── test_inventory_service.py
│   ├── test_revenue_service.py
│   ├── test_alerts_service.py
│   ├── test_customer_service.py
│   ├── test_dashboard_service.py
│   └── test_api_gateway.py
│
├── requirements.txt      # Shared Python dependencies
├── SETUP.md              # Extra setup notes (if present)
├── TESTING_GUIDE.md      # Testing strategy & commands
├── SERVICE_INTEGRATION.md# Service integration notes
└── README.md             # This file


## Notes on Technology Choices

FastAPI is used for all services, providing high-performance async APIs with automatic OpenAPI docs and type-based validation.

SQLAlchemy + SQLite are used where persistence is needed (Sales, Inventory) with a DB-per-service approach typical in microservice architectures.

The system is designed to be containerized and deployed to cloud platforms like IBM Cloud Code Engine using Dockerfiles and environment variables for configuration.

These choices support the project’s goals of clear architecture, independent deployment, and testability.