from typing import List
from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.user import User
from app.schemas.queue import QueueCreate, QueueUpdate, QueueResponse, QueueStatsResponse, RetryPolicyCreate, RetryPolicyResponse
from app.services.queue_service import QueueService
from app.core.dependencies import get_current_user, require_admin_in_org, get_org_membership

router = APIRouter(prefix="/queues", tags=["queues"])


@router.get("", response_model=List[QueueResponse])
def list_queues(
    project_id: str,
    org_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    get_org_membership(org_id, current_user, db)
    return QueueService.list_queues(db, project_id, org_id)


@router.post("", response_model=QueueResponse, status_code=status.HTTP_201_CREATED)
def create_queue(
    data: QueueCreate,
    org_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    require_admin_in_org(org_id, current_user, db)
    return QueueService.create_queue(db, data, org_id)


@router.get("/{queue_id}", response_model=QueueStatsResponse)
def get_queue(
    queue_id: str,
    org_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    get_org_membership(org_id, current_user, db)
    queue = QueueService._get_queue_with_org_check(db, queue_id, org_id)
    stats = QueueService.get_queue_stats(db, queue_id, org_id)
    
    # Merge queue attributes and stats
    resp_data = queue.__dict__.copy()
    resp_data.update(stats)
    return QueueStatsResponse(**resp_data)


@router.patch("/{queue_id}", response_model=QueueResponse)
def update_queue(
    queue_id: str,
    data: QueueUpdate,
    org_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    require_admin_in_org(org_id, current_user, db)
    return QueueService.update_queue(db, queue_id, data, org_id)


@router.post("/{queue_id}/pause", response_model=QueueResponse)
def pause_queue(
    queue_id: str,
    org_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    require_admin_in_org(org_id, current_user, db)
    return QueueService.pause_queue(db, queue_id, org_id)


@router.post("/{queue_id}/resume", response_model=QueueResponse)
def resume_queue(
    queue_id: str,
    org_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    require_admin_in_org(org_id, current_user, db)
    return QueueService.resume_queue(db, queue_id, org_id)


@router.delete("/{queue_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_queue(
    queue_id: str,
    org_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    require_admin_in_org(org_id, current_user, db)
    QueueService.delete_queue(db, queue_id, org_id)


@router.put("/{queue_id}/retry-policy", response_model=RetryPolicyResponse)
def upsert_retry_policy(
    queue_id: str,
    data: RetryPolicyCreate,
    org_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    require_admin_in_org(org_id, current_user, db)
    return QueueService.upsert_retry_policy(db, queue_id, data, org_id)
