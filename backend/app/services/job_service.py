import uuid
import base64
import json
from datetime import datetime, timedelta
from typing import List, Optional, Tuple

from sqlalchemy.orm import Session
from sqlalchemy import text, func
from fastapi import HTTPException, status

from app.models.job import Job
from app.models.job_execution import JobExecution
from app.models.job_log import JobLog
from app.models.queue import Queue
from app.models.project import Project
from app.models.dlq_entry import DLQEntry
from app.models.enums import JobStatus
from app.services.retry_service import RetryService
from app.schemas.job import JobSubmit
from app.config import settings


class JobService:

    @staticmethod
    def submit_job(db: Session, data: JobSubmit, correlation_id: str) -> Tuple[Job, bool]:
        """Submit a job. Returns (job, is_new). is_new=False for idempotent duplicates."""
        # Determine scheduled_at
        if data.delay_seconds is not None:
            scheduled_at = datetime.utcnow() + timedelta(seconds=data.delay_seconds)
        elif data.scheduled_at is not None:
            scheduled_at = data.scheduled_at
        else:
            scheduled_at = datetime.utcnow()

        # Handle idempotency
        if data.idempotency_key:
            existing = db.query(Job).filter(
                Job.queue_id == data.queue_id,
                Job.idempotency_key == data.idempotency_key,
            ).first()
            if existing:
                # Compare payload
                if existing.payload == data.payload:
                    return existing, False
                else:
                    raise HTTPException(
                        status_code=status.HTTP_409_CONFLICT,
                        detail={
                            "code": "CONFLICT",
                            "message": "Idempotency key exists with different payload",
                            "details": {},
                        },
                    )

        job = Job(
            id=uuid.uuid4(),
            queue_id=data.queue_id,
            payload=data.payload,
            priority=data.priority,
            idempotency_key=data.idempotency_key,
            batch_id=data.batch_id,
            scheduled_at=scheduled_at,
            max_attempts=data.max_attempts,
            retry_policy_id=data.retry_policy_id,
            correlation_id=correlation_id,
            status=JobStatus.queued,
        )
        try:
            db.add(job)
            db.commit()
        except Exception:
            db.rollback()
            # Re-check for race condition on idempotency_key
            if data.idempotency_key:
                existing = db.query(Job).filter(
                    Job.queue_id == data.queue_id,
                    Job.idempotency_key == data.idempotency_key,
                ).first()
                if existing:
                    return existing, False
            raise
        db.refresh(job)
        return job, True

    @staticmethod
    def get_jobs(
        db: Session,
        queue_id: Optional[str] = None,
        status_filter: Optional[str] = None,
        batch_id: Optional[str] = None,
        cursor: Optional[str] = None,
        limit: int = 50,
    ) -> Tuple[List[Job], Optional[str]]:
        query = db.query(Job)
        if queue_id:
            query = query.filter(Job.queue_id == queue_id)
        if status_filter:
            query = query.filter(Job.status == status_filter)
        if batch_id:
            query = query.filter(Job.batch_id == batch_id)

        # Cursor-based pagination
        if cursor:
            try:
                decoded = base64.b64decode(cursor.encode()).decode()
                cursor_data = json.loads(decoded)
                cursor_created_at = datetime.fromisoformat(cursor_data["created_at"])
                cursor_id = cursor_data["id"]
                query = query.filter(
                    (Job.created_at < cursor_created_at)
                    | ((Job.created_at == cursor_created_at) & (Job.id < cursor_id))
                )
            except Exception:
                pass  # Invalid cursor — just ignore it

        query = query.order_by(Job.created_at.desc(), Job.id.desc())
        jobs = query.limit(limit + 1).all()

        next_cursor = None
        if len(jobs) > limit:
            jobs = jobs[:limit]
            last = jobs[-1]
            cursor_data = {"created_at": last.created_at.isoformat(), "id": str(last.id)}
            next_cursor = base64.b64encode(json.dumps(cursor_data).encode()).decode()

        return jobs, next_cursor

    @staticmethod
    def get_job(db: Session, job_id: str, org_id: str) -> Job:
        job = (
            db.query(Job)
            .join(Queue, Job.queue_id == Queue.id)
            .join(Project, Queue.project_id == Project.id)
            .filter(Job.id == job_id, Project.org_id == org_id)
            .first()
        )
        if not job:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={"code": "NOT_FOUND", "message": "Job not found", "details": {}},
            )
        return job

    @staticmethod
    def retry_job(db: Session, job_id: str, org_id: str) -> Job:
        job = JobService.get_job(db, job_id, org_id)
        if job.status not in (JobStatus.failed, JobStatus.dead_letter, JobStatus.retrying):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={
                    "code": "BAD_REQUEST",
                    "message": f"Cannot retry job with status '{job.status}'",
                    "details": {},
                },
            )
        # Reset for manual retry
        job.status = JobStatus.queued
        job.attempt_number = 0
        job.claimed_by = None
        job.claimed_at = None
        job.lease_expires_at = None
        job.failed_at = None
        job.next_retry_at = None
        job.scheduled_at = datetime.utcnow()
        # Remove DLQ entry if any
        db.query(DLQEntry).filter(DLQEntry.job_id == job.id).delete()
        db.commit()
        db.refresh(job)
        return job

    @staticmethod
    def claim_jobs(db: Session, worker_id: uuid.UUID, limit: int = 10) -> List[Job]:
        """
        Atomically claim jobs using SELECT FOR UPDATE SKIP LOCKED.
        Respects per-queue concurrency limits.
        """
        now = datetime.utcnow()
        lease_expires = now + timedelta(seconds=settings.WORKER_LEASE_SECONDS)

        # Get non-paused queues and their concurrency limits
        queues = db.query(Queue).filter(Queue.is_paused == False).all()
        if not queues:
            return []

        all_claimed_jobs = []
        remaining_limit = limit

        for queue in queues:
            if remaining_limit <= 0:
                break

            # Count in-flight for this queue
            in_flight = db.query(func.count(Job.id)).filter(
                Job.queue_id == queue.id,
                Job.status.in_([JobStatus.claimed, JobStatus.running]),
            ).scalar() or 0

            available_slots = queue.concurrency_limit - in_flight
            if available_slots <= 0:
                continue

            claim_limit = min(available_slots, remaining_limit)

            # Atomic claim: SELECT FOR UPDATE SKIP LOCKED
            rows = db.execute(
                text("""
                    SELECT id FROM jobs
                    WHERE queue_id = :queue_id
                      AND status = 'queued'
                      AND scheduled_at <= :now
                    ORDER BY priority DESC, scheduled_at ASC
                    FOR UPDATE SKIP LOCKED
                    LIMIT :lim
                """),
                {"queue_id": str(queue.id), "now": now, "lim": claim_limit},
            ).fetchall()

            job_ids = [row[0] for row in rows]
            if not job_ids:
                continue

            db.execute(
                text("""
                    UPDATE jobs
                    SET status = 'claimed',
                        claimed_by = :worker_id,
                        claimed_at = :now,
                        lease_expires_at = :lease_expires
                    WHERE id = ANY(:job_ids::uuid[])
                """),
                {
                    "worker_id": str(worker_id),
                    "now": now,
                    "lease_expires": lease_expires,
                    "job_ids": [str(jid) for jid in job_ids],
                },
            )

            claimed = db.query(Job).filter(Job.id.in_(job_ids)).all()
            all_claimed_jobs.extend(claimed)
            remaining_limit -= len(claimed)

        db.commit()
        return all_claimed_jobs

    @staticmethod
    def start_job(db: Session, job_id: str, worker_id: uuid.UUID, execution_id: uuid.UUID) -> Job:
        job = db.query(Job).filter(Job.id == job_id).first()
        if job:
            job.status = JobStatus.running
            now = datetime.utcnow()
            job.lease_expires_at = now + timedelta(seconds=settings.WORKER_LEASE_SECONDS)
        db.commit()
        return job

    @staticmethod
    def complete_job(
        db: Session, job_id: str, execution_id: str, worker_id: str
    ) -> Job:
        job = db.query(Job).filter(Job.id == job_id).first()
        if not job:
            return None
        now = datetime.utcnow()
        job.status = JobStatus.completed
        job.completed_at = now

        execution = db.query(JobExecution).filter(JobExecution.id == execution_id).first()
        if execution:
            execution.status = JobStatus.completed
            execution.completed_at = now
            if execution.started_at:
                delta = now - execution.started_at
                execution.duration_ms = int(delta.total_seconds() * 1000)

        db.commit()
        db.refresh(job)
        return job

    @staticmethod
    def fail_job(
        db: Session, job_id: str, execution_id: str, worker_id: str, error_message: str
    ) -> Job:
        job = db.query(Job).filter(Job.id == job_id).first()
        if not job:
            return None

        policy = RetryService.get_effective_policy(db, job)
        new_attempt = job.attempt_number + 1
        now = datetime.utcnow()

        # Update execution record
        execution = db.query(JobExecution).filter(JobExecution.id == execution_id).first()
        if execution:
            execution.status = JobStatus.failed
            execution.completed_at = now
            execution.error_message = error_message
            if execution.started_at:
                delta = now - execution.started_at
                execution.duration_ms = int(delta.total_seconds() * 1000)

        # Log the failure
        log_entry = JobLog(
            id=uuid.uuid4(),
            job_id=job.id,
            execution_id=execution_id,
            level="ERROR",
            message=f"Attempt {new_attempt} failed: {error_message}",
            correlation_id=job.correlation_id,
        )
        db.add(log_entry)

        if new_attempt >= policy["max_attempts"]:
            # Dead-letter the job
            job.status = JobStatus.dead_letter
            job.failed_at = now
            job.attempt_number = new_attempt
            job.claimed_by = None
            job.lease_expires_at = None

            dlq = DLQEntry(
                id=uuid.uuid4(),
                job_id=job.id,
                queue_id=job.queue_id,
                reason=f"Max attempts ({policy['max_attempts']}) exceeded. Last error: {error_message}",
            )
            db.add(dlq)
        else:
            # Schedule retry
            delay = RetryService.next_delay_seconds(
                policy["strategy"],
                new_attempt,
                policy["base_delay_seconds"],
                policy["max_delay_seconds"],
                policy["jitter"],
            )
            next_retry_at = now + timedelta(seconds=delay)
            job.status = JobStatus.queued   # set back to queued with future scheduled_at
            job.attempt_number = new_attempt
            job.scheduled_at = next_retry_at
            job.next_retry_at = next_retry_at
            job.claimed_by = None
            job.claimed_at = None
            job.lease_expires_at = None

        db.commit()
        db.refresh(job)
        return job

    @staticmethod
    def get_job_executions(db: Session, job_id: str) -> List[JobExecution]:
        return (
            db.query(JobExecution)
            .filter(JobExecution.job_id == job_id)
            .order_by(JobExecution.attempt_number)
            .all()
        )

    @staticmethod
    def get_job_logs(db: Session, job_id: str) -> List[JobLog]:
        return (
            db.query(JobLog)
            .filter(JobLog.job_id == job_id)
            .order_by(JobLog.created_at)
            .all()
        )
