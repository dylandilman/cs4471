from datetime import datetime
from typing import Dict, List, Optional

from pydantic import BaseModel, HttpUrl


class ServiceRegistrationRequest(BaseModel):
    name: str                 # e.g. "sales-service"
    url: HttpUrl              # e.g. "http://127.0.0.1:8001"
    instance_id: Optional[str] = None
    tags: Optional[List[str]] = None
    ttl: Optional[int] = None  # seconds; if None, use default


class HeartbeatRequest(BaseModel):
    name: str
    instance_id: str


class DeregisterRequest(BaseModel):
    name: str
    instance_id: str


class ServiceInstance(BaseModel):
    name: str
    instance_id: str
    url: HttpUrl
    tags: List[str]
    ttl: int
    last_heartbeat: datetime
    expires_at: datetime


class ServicesResponse(BaseModel):
    services: List[ServiceInstance]


class HealthResponse(BaseModel):
    status: str
    role: str
    total_services: int
    config: Dict[str, object]


class RegistryInfoResponse(BaseModel):
    role: str
    peer_registry_url: Optional[str]
    replication_enabled: bool
    config: Dict[str, object]
