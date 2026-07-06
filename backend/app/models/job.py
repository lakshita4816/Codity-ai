import uuid
from datetime import datetime

from sqlalchemy import (
    Column, String, Integer, DateTime, Enum, ForeignKey, Index, text
)
from sqlalchemy.dialects.postgresql import UUID, JSON

from app.database import Base
from app.models.enums import JobStatus


class Job(Base):
    __tablename__ = "jobs"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    queue_id = Column(UUID(as_uuid=True), ForeignKey("queues.id", ondelete="CASCADE"), nullable=False)
    payload = Column(JSON, nullable=False)
    status = Column(Enum(JobStatus), nullable=False, default=JobStatus.queued, index=True)
    priority = Column(Integer, nullable=False, default=0)
    idempotency_key = Column(String, nullable=True)
    batch_id = Column(String, nullable=True, index=True)
    scheduled_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    claimed_at = Column(DateTime, nullable=True)
    claimed_by = Column(
        UUID(as_uuid=True),
        ForeignKey("workers.id", ondelete="SET NULL"),
        nullable=True,
    )
    lease_expires_at = Column(DateTime, nullable=True)
    completed_at = Column(DateTime, nullable=True)
    failed_at = Column(DateTime, nullable=True)
    attempt_number = Column(Integer, nullable=False, default=0)
    max_attempts = Column(Integer, nullable=True)
    retry_policy_id = Column(
        UUID(as_uuid=True),
        ForeignKey("retry_policies.id", ondelete="SET NULL"),
        nullable=True,
    )
    next_retry_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    correlation_id = Column(String, nullable=False, default=lambda: str(uuid.uuid4()))

    __table_args__ = (
        Index("ix_jobs_queue_status_scheduled", "queue_id", "status", "scheduled_at"),
        Index("ix_jobs_idempotency", "queue_id", "idempotency_key",
              unique=True,
              postgresql_where=text("idempotency_key IS NOT NULL")),
    )
