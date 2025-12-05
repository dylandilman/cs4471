# registry/Dockerfile

FROM python:3.11-slim

# Make logs more visible in Code Engine
ENV PYTHONUNBUFFERED=1

# Workdir inside container
WORKDIR /app

# Install dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy only the registry package (and any shared code if you add it later)
COPY registry ./registry

# Default env for demo – you can override these in Code Engine
ENV REGISTRY_ROLE=primary \
    SERVICE_TTL_SECONDS=60 \
    CLEANUP_INTERVAL_SECONDS=30

# FastAPI / Uvicorn port
EXPOSE 8000

# Start the registry
CMD ["uvicorn", "registry.main:app", "--host", "0.0.0.0", "--port", "8000"]
