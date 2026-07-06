import uuid
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict
from app.models.enums import RetryStrategy


class RetryPolicyCreate(BaseModel):
    name: str
    strategy: RetryStrategy = RetryStrategy.exponential
    max_attempts: int = 3
    base_delay_seconds: int = 60
    max_delay_seconds: int = 3600
    jitter: bool = True


class RetryPolicyUpdate(BaseModel):
    name: Optional[str] = None
    strategy: Optional[RetryStrategy] = None
    max_attempts: Optional[int] = None
    base_delay_seconds: Optional[int] = None
    max_delay_seconds: Optional[int] = None
    jitter: Optional[bool] = None


class RetryPolicyResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    strategy: RetryStrategy
    max_attempts: int
    base_delay_seconds: int
    max_delay_seconds: int
    jitter: bool


class QueueCreate(BaseModel):
    name: str
    project_id: uuid.UUID
    priority: int = 0
    concurrency_limit: int = 10
    retry_policy_id: Optional[uuid.UUID] = None


class QueueUpdate(BaseModel):
    name: Optional[str] = None
    priority: Optional[int] = None
    concurrency_limit: Optional[int] = None
    retry_policy_id: Optional[uuid.UUID] = None


class QueueResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    project_id: uuid.UUID
    priority: int
    concurrency_limit: int
    is_paused: bool
    retry_policy_id: Optional[uuid.UUID] = None
    created_at: datetime


class QueueStatsResponse(QueueResponse):
    depth: int = 0
    in_flight: int = 0
    completed_count: int = 0
    failed_count: int = 0
    dlq_count: int = 0
