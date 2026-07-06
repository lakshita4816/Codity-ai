import uuid
from datetime import datetime

from sqlalchemy import Column, String, Integer, Boolean, DateTime, Enum, Index
from sqlalchemy.dialects.postgresql import UUID, JSON

from app.database import Base
from app.models.enums import WorkerStatus


class Worker(Base):
    __tablename__ = "workers"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String, nullable=False)
    concurrency = Column(Integer, nullable=False)
    status = Column(Enum(WorkerStatus), nullable=False, default=WorkerStatus.active)
    last_heartbeat_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    registered_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    metadata_ = Column("metadata", JSON, nullable=True)

    __table_args__ = (
        Index("ix_workers_status_heartbeat", "status", "last_heartbeat_at"),
    )
