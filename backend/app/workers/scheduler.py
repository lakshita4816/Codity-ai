import logging
import uuid
import time
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from croniter import croniter

from app.database import SessionLocal
from app.models.scheduled_job import ScheduledJob
from app.models.job import Job
from app.models.enums import JobStatus
from app.config import settings
from app.services.worker_service import WorkerService

logger = logging.getLogger(__name__)


class SchedulerProcess:
    def __init__(self):
        self.running = False

    def run(self):
        self.running = True
        logger.info("Scheduler started.")
        while self.running:
            try:
                self.tick()
            except Exception as e:
                logger.error(f"Scheduler error during tick: {e}")
            time.sleep(settings.CRON_TICK_INTERVAL_SECONDS)

    def stop(self):
        self.running = False

    def tick(self):
        now = datetime.utcnow()
        with SessionLocal() as db:
            # 1. Sweep stale workers
            stale_count = WorkerService.sweep_stale_workers(db)
            if stale_count > 0:
                logger.info(f"Marked {stale_count} workers as stale.")

            # 2. Check leases
            self._sweep_expired_leases(db, now)

            # 3. Schedule cron jobs
            self._process_cron_jobs(db, now)

    def _sweep_expired_leases(self, db: Session, now: datetime):
        # Find running jobs where lease_expires_at < now
        expired_jobs = (
            db.query(Job)
            .filter(
                Job.status.in_([JobStatus.running, JobStatus.claimed]),
                Job.lease_expires_at < now,
            )
            .all()
        )
        if not expired_jobs:
            return

        from app.services.job_service import JobService

        for job in expired_jobs:
            logger.warning(f"Lease expired for job {job.id}. Attempting fail/retry.")
            # find latest execution to fail
            executions = JobService.get_job_executions(db, str(job.id))
            execution_id = str(executions[-1].id) if executions else None
            
            if execution_id:
                JobService.fail_job(db, str(job.id), execution_id, str(job.claimed_by) if job.claimed_by else "", "Lease expired")
            else:
                # no execution, just reset
                job.status = JobStatus.queued
                job.claimed_by = None
                job.claimed_at = None
                job.lease_expires_at = None
                db.commit()

    def _process_cron_jobs(self, db: Session, now: datetime):
        active_jobs = db.query(ScheduledJob).filter(ScheduledJob.is_active == True).all()
        for s_job in active_jobs:
            if not s_job.next_fire_at:
                try:
                    c = croniter(s_job.cron_expression, now)
                    s_job.next_fire_at = c.get_next(datetime)
                    db.commit()
                except Exception as e:
                    logger.error(f"Invalid cron on {s_job.id}: {e}")
                continue

            if now >= s_job.next_fire_at:
                # Trigger
                new_job = Job(
                    id=uuid.uuid4(),
                    queue_id=s_job.queue_id,
                    payload=s_job.payload,
                    status=JobStatus.queued,
                    scheduled_at=now,
                    correlation_id=f"cron-{s_job.id}-{int(now.timestamp())}"
                )
                db.add(new_job)
                s_job.last_fired_at = now
                try:
                    c = croniter(s_job.cron_expression, now)
                    s_job.next_fire_at = c.get_next(datetime)
                except Exception:
                    pass
                db.commit()
                logger.info(f"Cron triggered job {new_job.id} for scheduled_job {s_job.id}")
