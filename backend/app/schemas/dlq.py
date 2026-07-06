import uuid
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict


class DLQEntryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    job_id: uuid.UUID
    queue_id: Optional[uuid.UUID] = None
    reason: str
    created_at: datetime
    requeued_at: Optional[datetime] = None
