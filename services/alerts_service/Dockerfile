# services/alerts_service/Dockerfile

FROM python:3.11-slim

# Flush logs immediately (better for Code Engine)
ENV PYTHONUNBUFFERED=1

WORKDIR /app

# Install shared dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy only the alerts_service package into the container
COPY services/alerts_service ./alerts_service

# Default envs (overridden in IBM Cloud)
ENV SERVICE_NAME="alerts-service" \
    SERVICE_URL="http://127.0.0.1:8003" \
    REGISTRY_URL="http://127.0.0.1:8000"

# Alerts service listens on 8003
EXPOSE 8003

# Run FastAPI app
CMD ["uvicorn", "alerts_service.main:app", "--host", "0.0.0.0", "--port", "8003"]
