import uuid
from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from croniter import croniter

from app.database import get_db
from app.models.user import User
from app.models.scheduled_job import ScheduledJob
from app.schemas.scheduled_job import ScheduledJobCreate, ScheduledJobUpdate, ScheduledJobResponse
from app.services.queue_service import QueueService
from app.core.dependencies import get_current_user, require_admin_in_org

router = APIRouter(prefix="/scheduled-jobs", tags=["scheduled-jobs"])


@router.post("", response_model=ScheduledJobResponse, status_code=status.HTTP_201_CREATED)
def create_scheduled_job(
    data: ScheduledJobCreate,
    org_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    require_admin_in_org(org_id, current_user, db)
    QueueService._get_queue_with_org_check(db, str(data.queue_id), org_id)
    
    if not croniter.is_valid(data.cron_expression):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"code": "BAD_REQUEST", "message": "Invalid cron expression", "details": {}},
        )
        
    job = ScheduledJob(
        id=uuid.uuid4(),
        name=data.name,
        queue_id=data.queue_id,
        cron_expression=data.cron_expression,
        payload=data.payload,
        is_active=True,
    )
    db.add(job)
    db.commit()
    db.refresh(job)
    return job


@router.patch("/{job_id}", response_model=ScheduledJobResponse)
def update_scheduled_job(
    job_id: str,
    data: ScheduledJobUpdate,
    org_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    require_admin_in_org(org_id, current_user, db)
    job = db.query(ScheduledJob).filter(ScheduledJob.id == job_id).first()
    if not job:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "NOT_FOUND", "message": "Scheduled job not found", "details": {}},
        )
        
    # verify queue org
    QueueService._get_queue_with_org_check(db, str(job.queue_id), org_id)

    if data.cron_expression and not croniter.is_valid(data.cron_expression):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"code": "BAD_REQUEST", "message": "Invalid cron expression", "details": {}},
        )

    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(job, field, value)
        
    db.commit()
    db.refresh(job)
    return job


@router.delete("/{job_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_scheduled_job(
    job_id: str,
    org_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    require_admin_in_org(org_id, current_user, db)
    job = db.query(ScheduledJob).filter(ScheduledJob.id == job_id).first()
    if not job:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "NOT_FOUND", "message": "Scheduled job not found", "details": {}},
        )
    QueueService._get_queue_with_org_check(db, str(job.queue_id), org_id)
    
    db.delete(job)
    db.commit()


@router.get("", response_model=List[ScheduledJobResponse])
def list_scheduled_jobs(
    org_id: str,
    queue_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    require_admin_in_org(org_id, current_user, db)
    QueueService._get_queue_with_org_check(db, queue_id, org_id)
    
    return db.query(ScheduledJob).filter(ScheduledJob.queue_id == queue_id).all()
