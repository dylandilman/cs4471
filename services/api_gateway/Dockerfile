# services/api_gateway/Dockerfile

FROM python:3.11-slim

# Flush logs immediately (important in Code Engine)
ENV PYTHONUNBUFFERED=1

WORKDIR /app

# Install shared dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy only the api_gateway package into the container
COPY services/api_gateway ./api_gateway

# Default envs (overridden in IBM Cloud)
ENV SERVICE_NAME="api-gateway" \
    SERVICE_URL="http://127.0.0.1:8007" \
    REGISTRY_URL="http://127.0.0.1:8000" \
    GATEWAY_API_KEY="" \
    RATE_LIMIT_REQUESTS="100" \
    RATE_LIMIT_WINDOW_SECONDS="60" \
    PROXY_TIMEOUT_SECONDS="10.0"

# API Gateway listens on 8007
EXPOSE 8007

# Run the FastAPI app
CMD ["uvicorn", "api_gateway.main:app", "--host", "0.0.0.0", "--port", "8007"]
