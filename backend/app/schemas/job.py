import uuid
from datetime import datetime
from typing import Optional, Dict, Any
from pydantic import BaseModel, ConfigDict


class JobSubmit(BaseModel):
    queue_id: uuid.UUID
    payload: Dict[str, Any]
    priority: int = 0
    idempotency_key: Optional[str] = None
    batch_id: Optional[str] = None
    scheduled_at: Optional[datetime] = None
    delay_seconds: Optional[int] = None
    max_attempts: Optional[int] = None
    retry_policy_id: Optional[uuid.UUID] = None


class JobResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    queue_id: uuid.UUID
    payload: Dict[str, Any]
    status: str
    priority: int
    idempotency_key: Optional[str] = None
    batch_id: Optional[str] = None
    scheduled_at: datetime
    attempt_number: int
    created_at: datetime
    correlation_id: str
    claimed_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    failed_at: Optional[datetime] = None
    next_retry_at: Optional[datetime] = None
    max_attempts: Optional[int] = None


class JobExecutionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    job_id: uuid.UUID
    worker_id: Optional[uuid.UUID] = None
    attempt_number: int
    status: str
    started_at: datetime
    completed_at: Optional[datetime] = None
    duration_ms: Optional[int] = None
    error_message: Optional[str] = None


class JobLogResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    job_id: uuid.UUID
    execution_id: Optional[uuid.UUID] = None
    level: str
    message: str
    created_at: datetime
    correlation_id: Optional[str] = None
