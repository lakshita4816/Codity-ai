import uuid
from datetime import datetime
from typing import Optional, Dict, Any
from pydantic import BaseModel, ConfigDict


class WorkerRegister(BaseModel):
    name: str
    concurrency: int = 4
    metadata: Optional[Dict[str, Any]] = None


class WorkerHeartbeatRequest(BaseModel):
    load: int = 0


class WorkerResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    concurrency: int
    status: str
    last_heartbeat_at: datetime
    registered_at: datetime


class WorkerHeartbeatResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    worker_id: uuid.UUID
    load: int
    timestamp: datetime
