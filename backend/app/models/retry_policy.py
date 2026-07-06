import uuid
from datetime import datetime

from sqlalchemy import Column, String, Integer, Boolean, DateTime, Enum
from sqlalchemy.dialects.postgresql import UUID

from app.database import Base
from app.models.enums import RetryStrategy


class RetryPolicy(Base):
    __tablename__ = "retry_policies"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String, nullable=False)
    strategy = Column(Enum(RetryStrategy), nullable=False, default=RetryStrategy.exponential)
    max_attempts = Column(Integer, nullable=False, default=3)
    base_delay_seconds = Column(Integer, nullable=False, default=60)
    max_delay_seconds = Column(Integer, nullable=False, default=3600)
    jitter = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
