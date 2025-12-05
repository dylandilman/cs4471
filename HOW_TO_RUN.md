## How to Run the System (Windows 11, PowerShell, Zipped Folder)

These steps assume:

- You are on **Windows 11**
- You are using **PowerShell**
- You have **Python 3.10+** installed



### 1. Quick Setup

Extract the folder and place the main folder anywhere on your PC. Once done enter that folder at the projects root. Then do the following



### 2. Create and Activate Virtual Environment

In the **project root**:

```
python -m venv .venv
.\.venv\Scripts\activate
```

### 3. Install Dependencies
```
pip install --upgrade pip
pip install -r requirements.txt
```

### START THE SERVICES IN THIS ORDER (each block of code needs a seperate terminal if running locally and not on IBM Cloud which I assume you won't do):
```
.\.venv\Scripts\activate

$env:REGISTRY_ROLE = "primary"
$env:REGISTRY_URL  = "http://127.0.0.1:8000"
$env:SERVICE_NAME  = "primary-registry"
$env:SERVICE_URL   = "http://127.0.0.1:8000"

uvicorn registry.main:app --reload --port 8000
```

ENDPOINTS: /health, /services, /registry-info 

EX: 
http://127.0.0.1:8000/health or http://127.0.0.1:8000/services or http://127.0.0.1:8000/registry-info


### Now, Sales Service:

```
$env:REGISTRY_URL = "http://127.0.0.1:8000"
$env:SERVICE_NAME = "sales-service"
$env:SERVICE_URL  = "http://127.0.0.1:8001"

uvicorn services.sales_service.main:app --reload --port 8001
```


Main endpoint: /docs -- Check that so you can find the full list of endpoints.


### Inventory Service:

```
$env:REGISTRY_URL = "http://127.0.0.1:8000"
$env:SERVICE_NAME = "inventory-service"
$env:SERVICE_URL  = "http://127.0.0.1:8002"

uvicorn services.inventory_service.main:app --reload --port 8002
```

Main endpoint: /docs -- Check that so you can find the full list of endpoints.


### Revenue Service:

```
$env:REGISTRY_URL = "http://127.0.0.1:8000"
$env:SERVICE_NAME = "revenue-service"
$env:SERVICE_URL  = "http://127.0.0.1:8003"

uvicorn services.revenue_service.main:app --reload --port 8003
```
Main endpoint: /docs -- Check that so you can find the full list of endpoints.

### Alert Service:

```
$env:REGISTRY_URL = "http://127.0.0.1:8000"
$env:SERVICE_NAME = "alerts-service"
$env:SERVICE_URL  = "http://127.0.0.1:8004"

uvicorn services.alerts_service.main:app --reload --port 8004
```

Main endpoint: /docs -- Check that so you can find the full list of endpoints.

### Customer Service

```
$env:REGISTRY_URL = "http://127.0.0.1:8000"
$env:SERVICE_NAME = "customer-service"
$env:SERVICE_URL  = "http://127.0.0.1:8005"

uvicorn services.customer_service.main:app --reload --port 8005
```

Main endpoint: /docs -- Check that so you can find the full list of endpoints.


### Dashboard - The dashboard visualizes registry status and active services.

```
$env:REGISTRY_URL     = "http://127.0.0.1:8000"
$env:SERVICE_NAME     = "dashboard-service"
$env:SERVICE_URL      = "http://127.0.0.1:8006"
$env:REFRESH_INTERVAL = "5"

uvicorn services.dashboard_service.main:app --reload --port 8006
```

The page will show:

- Registry role, health, TTL, peer URL

- All registered services and instances


### API Gateway 

- The API Gateway adds:

- API key protection

- Rate limiting

- A unified proxy to all services

- Aggregated system summary

```
$env:REGISTRY_URL    = "http://127.0.0.1:8000"
$env:SERVICE_NAME    = "api-gateway"
$env:SERVICE_URL     = "http://127.0.0.1:8007"
$env:GATEWAY_API_KEY = "test-key"

uvicorn services.api_gateway.main:app --reload --port 8007
```


Key endpoints:

- Health (no API key):
http://127.0.0.1:8007/health

- List services (requires header X-API-Key: test-key):
http://127.0.0.1:8007/services

- Aggregated summary (requires API key):
http://127.0.0.1:8007/aggregate/summary

- Proxy to a service (requires API key), e.g. Sales:
http://127.0.0.1:8007/proxy/sales-service/sales


### NEARLY THE END
Checking Everything is Running

Visit the registry services list:

http://127.0.0.1:8000/services

You should see entries for:

sales-service

inventory-service

revenue-service

alerts-service

customer-service

dashboard-service

api-gateway

Visit the dashboard:

http://127.0.0.1:8006/

It should show registry info and a grid of services.

Visit the gateway summary (with API key):

http://127.0.0.1:8007/aggregate/summary

This returns JSON showing each service and instance health.


### I suggest using pytest to test each test in the tests directory/folder

Examples:

```
pytest tests/test_registry.py
pytest tests/test_dashboard_service.py
pytest tests/test_api_gateway.py
```

### Finally, to stop everything ctrl+c the terminals. Services will deregister from the registry. Any remaining registrations will eventually expire via the registry’s TTL mechanism.