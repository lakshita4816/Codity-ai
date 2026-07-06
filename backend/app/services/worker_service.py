import uuid
from datetime import datetime, timedelta
from typing import List, Optional
from sqlalchemy.orm import Session
from sqlalchemy import func
from fastapi import HTTPException, status

from app.models.worker import Worker
from app.models.worker_heartbeat import WorkerHeartbeat
from app.models.enums import WorkerStatus
from app.schemas.worker import WorkerRegister, WorkerHeartbeatRequest
from app.config import settings


class WorkerService:

    @staticmethod
    def register_worker(db: Session, data: WorkerRegister) -> Worker:
        worker = Worker(
            id=uuid.uuid4(),
            name=data.name,
            concurrency=data.concurrency,
            status=WorkerStatus.active,
            metadata_=data.metadata,
        )
        db.add(worker)
        db.commit()
        db.refresh(worker)
        return worker

    @staticmethod
    def heartbeat(db: Session, worker_id: str, data: WorkerHeartbeatRequest) -> WorkerHeartbeat:
        worker = db.query(Worker).filter(Worker.id == worker_id).first()
        if not worker:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={"code": "NOT_FOUND", "message": "Worker not found", "details": {}},
            )

        now = datetime.utcnow()
        worker.last_heartbeat_at = now
        worker.status = WorkerStatus.active

        heartbeat = WorkerHeartbeat(
            id=uuid.uuid4(),
            worker_id=worker.id,
            load=data.load,
            timestamp=now,
        )
        db.add(heartbeat)
        db.commit()
        db.refresh(heartbeat)
        return heartbeat

    @staticmethod
    def deregister_worker(db: Session, worker_id: str) -> Worker:
        worker = db.query(Worker).filter(Worker.id == worker_id).first()
        if not worker:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={"code": "NOT_FOUND", "message": "Worker not found", "details": {}},
            )
        worker.status = WorkerStatus.deregistered
        db.commit()
        db.refresh(worker)
        return worker

    @staticmethod
    def list_workers(db: Session, status_filter: Optional[WorkerStatus] = None) -> List[Worker]:
        query = db.query(Worker)
        if status_filter:
            query = query.filter(Worker.status == status_filter)
        return query.order_by(Worker.registered_at.desc()).all()

    @staticmethod
    def sweep_stale_workers(db: Session) -> int:
        """Mark workers as stale if they haven't heartbeated in STALE_WORKER_THRESHOLD_SECONDS."""
        threshold = datetime.utcnow() - timedelta(seconds=settings.STALE_WORKER_THRESHOLD_SECONDS)
        stale_workers = (
            db.query(Worker)
            .filter(
                Worker.status == WorkerStatus.active,
                Worker.last_heartbeat_at < threshold,
            )
            .all()
        )
        
        count = 0
        for w in stale_workers:
            w.status = WorkerStatus.stale
            count += 1
            
        if count > 0:
            db.commit()
            
        return count
