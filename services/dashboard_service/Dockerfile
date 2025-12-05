# services/dashboard_service/Dockerfile

FROM python:3.11-slim

# Flush logs immediately for Code Engine
ENV PYTHONUNBUFFERED=1

WORKDIR /app

# Install shared dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy the dashboard service package (including templates & static)
COPY services/dashboard_service ./dashboard_service

# Default envs (overridden in IBM Cloud)
ENV SERVICE_NAME="dashboard-service" \
    SERVICE_URL="http://127.0.0.1:8006" \
    REGISTRY_URL="http://127.0.0.1:8000" \
    REFRESH_INTERVAL_SECONDS="5" \
    REGISTRY_TIMEOUT_SECONDS="5.0"

# Dashboard listens on 8006
EXPOSE 8006

# Run FastAPI app
CMD ["uvicorn", "dashboard_service.main:app", "--host", "0.0.0.0", "--port", "8006"]
