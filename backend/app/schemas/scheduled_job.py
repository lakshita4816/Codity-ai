import uuid
from datetime import datetime
from typing import Optional, Dict, Any
from pydantic import BaseModel, ConfigDict


class ScheduledJobCreate(BaseModel):
    name: str
    queue_id: uuid.UUID
    cron_expression: str
    payload: Dict[str, Any]


class ScheduledJobUpdate(BaseModel):
    name: Optional[str] = None
    cron_expression: Optional[str] = None
    payload: Optional[Dict[str, Any]] = None
    is_active: Optional[bool] = None


class ScheduledJobResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    queue_id: uuid.UUID
    cron_expression: str
    payload: Dict[str, Any]
    is_active: bool
    last_fired_at: Optional[datetime] = None
    next_fire_at: Optional[datetime] = None
    created_at: datetime
