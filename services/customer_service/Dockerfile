# services/customer_service/Dockerfile

FROM python:3.11-slim

# Flush logs immediately (better in Code Engine)
ENV PYTHONUNBUFFERED=1

WORKDIR /app

# Install shared dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy only the customer_service package into the container
COPY services/customer_service ./customer_service

# Default envs (overridden in IBM Cloud)
ENV SERVICE_NAME="customer-service" \
    SERVICE_URL="http://127.0.0.1:8004" \
    REGISTRY_URL="http://127.0.0.1:8000"

# Customer service listens on 8004
EXPOSE 8004

# Run FastAPI app
CMD ["uvicorn", "customer_service.main:app", "--host", "0.0.0.0", "--port", "8004"]
