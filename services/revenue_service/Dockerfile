# services/revenue_service/Dockerfile

FROM python:3.11-slim

# Make logs unbuffered for Code Engine
ENV PYTHONUNBUFFERED=1

WORKDIR /app

# Install shared dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy only the revenue_service package into the container
COPY services/revenue_service ./revenue_service

# Default envs (overridden in IBM Cloud)
ENV SERVICE_NAME="revenue-service" \
    SERVICE_URL="http://127.0.0.1:8005" \
    REGISTRY_URL="http://127.0.0.1:8000"

# Revenue service listens on 8005
EXPOSE 8005

# Run FastAPI app
CMD ["uvicorn", "revenue_service.main:app", "--host", "0.0.0.0", "--port", "8005"]
