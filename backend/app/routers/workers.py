from typing import List, Optional
from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.enums import WorkerStatus
from app.schemas.worker import WorkerRegister, WorkerHeartbeatRequest, WorkerResponse, WorkerHeartbeatResponse
from app.services.worker_service import WorkerService

router = APIRouter(prefix="/workers", tags=["workers"])


@router.post("/register", response_model=WorkerResponse, status_code=status.HTTP_201_CREATED)
def register_worker(data: WorkerRegister, db: Session = Depends(get_db)):
    # Note: Worker endpoints don't strictly require a user token for simplicity of worker setup,
    # but in a real app you'd use a special worker token. We'll leave them open for now based on requirements.
    return WorkerService.register_worker(db, data)


@router.post("/{worker_id}/heartbeat", response_model=WorkerHeartbeatResponse)
def worker_heartbeat(worker_id: str, data: WorkerHeartbeatRequest, db: Session = Depends(get_db)):
    return WorkerService.heartbeat(db, worker_id, data)


@router.post("/{worker_id}/deregister", response_model=WorkerResponse)
def deregister_worker(worker_id: str, db: Session = Depends(get_db)):
    return WorkerService.deregister_worker(db, worker_id)


@router.get("", response_model=List[WorkerResponse])
def list_workers(status: Optional[WorkerStatus] = None, db: Session = Depends(get_db)):
    return WorkerService.list_workers(db, status_filter=status)
