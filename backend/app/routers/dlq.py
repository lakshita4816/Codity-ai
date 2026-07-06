from typing import List
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.user import User
from app.models.dlq_entry import DLQEntry
from app.models.job import Job
from app.models.enums import JobStatus
from app.schemas.dlq import DLQEntryResponse
from app.schemas.job import JobResponse
from app.services.queue_service import QueueService
from app.core.dependencies import get_current_user, require_admin_in_org

router = APIRouter(prefix="/dlq", tags=["dlq"])


@router.get("", response_model=List[DLQEntryResponse])
def list_dlq(
    queue_id: str,
    org_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    require_admin_in_org(org_id, current_user, db)
    QueueService._get_queue_with_org_check(db, queue_id, org_id)
    
    return db.query(DLQEntry).filter(DLQEntry.queue_id == queue_id).all()


@router.post("/{dlq_id}/requeue", response_model=JobResponse)
def requeue_dlq_entry(
    dlq_id: str,
    org_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    require_admin_in_org(org_id, current_user, db)
    
    entry = db.query(DLQEntry).filter(DLQEntry.id == dlq_id).first()
    if not entry:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "NOT_FOUND", "message": "DLQ entry not found", "details": {}},
        )
    QueueService._get_queue_with_org_check(db, str(entry.queue_id), org_id)
    
    job = db.query(Job).filter(Job.id == entry.job_id).first()
    if not job:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "NOT_FOUND", "message": "Job not found", "details": {}},
        )
        
    job.status = JobStatus.queued
    job.attempt_number = 0
    job.claimed_by = None
    job.claimed_at = None
    job.lease_expires_at = None
    job.failed_at = None
    job.next_retry_at = None
    job.scheduled_at = datetime.utcnow()
    
    now = datetime.utcnow()
    entry.requeued_at = now
    entry.requeued_by = current_user.id
    
    db.commit()
    db.refresh(job)
    return job
