from typing import Optional
from fastapi import APIRouter, Depends, Request, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.user import User
from app.schemas.job import JobSubmit, JobResponse
from app.schemas.common import PaginatedResponse
from app.services.job_service import JobService
from app.services.queue_service import QueueService
from app.core.dependencies import get_current_user, get_org_membership

router = APIRouter(prefix="/jobs", tags=["jobs"])


@router.post("", response_model=JobResponse, status_code=status.HTTP_201_CREATED)
def submit_job(
    data: JobSubmit,
    org_id: str,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    get_org_membership(org_id, current_user, db)
    # verify queue belongs to org
    QueueService._get_queue_with_org_check(db, str(data.queue_id), org_id)
    
    correlation_id = getattr(request.state, "correlation_id", "")
    job, is_new = JobService.submit_job(db, data, correlation_id)
    return job


@router.get("", response_model=PaginatedResponse[JobResponse])
def list_jobs(
    org_id: str,
    queue_id: Optional[str] = None,
    status_filter: Optional[str] = None,
    batch_id: Optional[str] = None,
    cursor: Optional[str] = None,
    limit: int = 50,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    get_org_membership(org_id, current_user, db)
    if queue_id:
        QueueService._get_queue_with_org_check(db, queue_id, org_id)
        
    jobs, next_cursor = JobService.get_jobs(db, queue_id, status_filter, batch_id, cursor, limit)
    
    # Needs to be dict for the generic model
    return {
        "items": jobs,
        "next_cursor": next_cursor,
        "total": len(jobs)  # In a real app we might not compute exact total if large
    }


@router.get("/{job_id}", response_model=JobResponse)
def get_job(
    job_id: str,
    org_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    get_org_membership(org_id, current_user, db)
    return JobService.get_job(db, job_id, org_id)


@router.post("/{job_id}/retry", response_model=JobResponse)
def retry_job(
    job_id: str,
    org_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    get_org_membership(org_id, current_user, db)
    return JobService.retry_job(db, job_id, org_id)


@router.get("/{job_id}/executions")
def get_job_executions(
    job_id: str,
    org_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    get_org_membership(org_id, current_user, db)
    JobService.get_job(db, job_id, org_id)  # authorization check
    executions = JobService.get_job_executions(db, job_id)
    return [
        {
            "id": str(e.id),
            "job_id": str(e.job_id),
            "worker_id": str(e.worker_id) if e.worker_id else None,
            "attempt_number": e.attempt_number,
            "status": e.status,
            "started_at": e.started_at.isoformat() if e.started_at else None,
            "completed_at": e.completed_at.isoformat() if e.completed_at else None,
            "duration_ms": e.duration_ms,
            "error_message": e.error_message,
        }
        for e in executions
    ]


@router.get("/{job_id}/logs")
def get_job_logs(
    job_id: str,
    org_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    get_org_membership(org_id, current_user, db)
    JobService.get_job(db, job_id, org_id)  # authorization check
    logs = JobService.get_job_logs(db, job_id)
    return [
        {
            "id": str(l.id),
            "job_id": str(l.job_id),
            "level": l.level,
            "message": l.message,
            "correlation_id": l.correlation_id,
            "created_at": l.created_at.isoformat() if l.created_at else None,
        }
        for l in logs
    ]


@router.post("/batch", status_code=status.HTTP_201_CREATED)
def submit_batch_jobs(
    jobs: list[JobSubmit],
    org_id: str,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Submit multiple jobs atomically. All jobs must belong to queues in the same org."""
    get_org_membership(org_id, current_user, db)
    if not jobs:
        from fastapi import HTTPException as _HTTPException
        raise _HTTPException(status_code=400, detail={"code": "BAD_REQUEST", "message": "Job list cannot be empty", "details": {}})
    correlation_id = getattr(request.state, "correlation_id", "")
    results = []
    for job_data in jobs:
        QueueService._get_queue_with_org_check(db, str(job_data.queue_id), org_id)
        job, is_new = JobService.submit_job(db, job_data, correlation_id)
        results.append({"id": str(job.id), "status": job.status, "is_new": is_new})
    return {"submitted": len(results), "jobs": results}

