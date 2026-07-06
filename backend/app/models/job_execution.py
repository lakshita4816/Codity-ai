import uuid
from datetime import datetime

from sqlalchemy import Column, Integer, DateTime, Enum, Text, ForeignKey, Index
from sqlalchemy.dialects.postgresql import UUID

from app.database import Base
from app.models.enums import JobStatus


class JobExecution(Base):
    __tablename__ = "job_executions"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    job_id = Column(UUID(as_uuid=True), ForeignKey("jobs.id", ondelete="CASCADE"), nullable=False)
    worker_id = Column(
        UUID(as_uuid=True),
        ForeignKey("workers.id", ondelete="RESTRICT"),
        nullable=True,
    )
    attempt_number = Column(Integer, nullable=False, default=0)
    status = Column(Enum(JobStatus), nullable=False, default=JobStatus.running)
    started_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    completed_at = Column(DateTime, nullable=True)
    duration_ms = Column(Integer, nullable=True)
    error_message = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    __table_args__ = (
        Index("ix_job_executions_job_id", "job_id"),
    )
