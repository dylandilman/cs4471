# services/sales_service/Dockerfile

FROM python:3.11-slim

ENV PYTHONUNBUFFERED=1

WORKDIR /app

# Install dependencies (shared for all services)
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy only the sales_service package into the container
COPY services/sales_service ./sales_service

# Default envs (overridden in Code Engine)
ENV SERVICE_NAME="sales-service" \
    SERVICE_URL="http://127.0.0.1:8001" \
    REGISTRY_URL="http://127.0.0.1:8000" \
    DATABASE_URL="sqlite:///./sales.db"

# FastAPI with Uvicorn runs on 8001 (to match SERVICE_URL default)
EXPOSE 8001

CMD ["uvicorn", "sales_service.main:app", "--host", "0.0.0.0", "--port", "8001"]
