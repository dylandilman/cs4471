# services/inventory_service/Dockerfile

FROM python:3.11-slim

# Ensure logs flush to stdout immediately
ENV PYTHONUNBUFFERED=1

WORKDIR /app

# Install shared dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy only the inventory_service package into the container
COPY services/inventory_service ./inventory_service

# Default envs (overridden in IBM Code Engine)
ENV SERVICE_NAME="inventory-service" \
    SERVICE_URL="http://127.0.0.1:8002" \
    REGISTRY_URL="http://127.0.0.1:8000" \
    DATABASE_URL="sqlite:///./inventory.db"

# Inventory service listens on 8002
EXPOSE 8002

# Run the FastAPI app
CMD ["uvicorn", "inventory_service.main:app", "--host", "0.0.0.0", "--port", "8002"]
