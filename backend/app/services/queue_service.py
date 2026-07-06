import uuid
from typing import List, Optional, Dict
from sqlalchemy.orm import Session
from sqlalchemy import func
from fastapi import HTTPException, status

from app.models.queue import Queue
from app.models.project import Project
from app.models.job import Job
from app.models.dlq_entry import DLQEntry
from app.models.retry_policy import RetryPolicy
from app.models.enums import JobStatus
from app.schemas.queue import QueueCreate, QueueUpdate, RetryPolicyCreate, RetryPolicyUpdate


class QueueService:

    @staticmethod
    def _get_queue_with_org_check(db: Session, queue_id: str, org_id: str) -> Queue:
        queue = (
            db.query(Queue)
            .join(Project, Queue.project_id == Project.id)
            .filter(Queue.id == queue_id, Project.org_id == org_id)
            .first()
        )
        if not queue:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={"code": "NOT_FOUND", "message": "Queue not found", "details": {}},
            )
        return queue

    @staticmethod
    def get_queue_stats(db: Session, queue_id: str, org_id: str) -> Dict:
        queue = QueueService._get_queue_with_org_check(db, queue_id, org_id)
        depth = db.query(func.count(Job.id)).filter(
            Job.queue_id == queue.id, Job.status == JobStatus.queued
        ).scalar() or 0
        in_flight = db.query(func.count(Job.id)).filter(
            Job.queue_id == queue.id,
            Job.status.in_([JobStatus.claimed, JobStatus.running]),
        ).scalar() or 0
        completed_count = db.query(func.count(Job.id)).filter(
            Job.queue_id == queue.id, Job.status == JobStatus.completed
        ).scalar() or 0
        failed_count = db.query(func.count(Job.id)).filter(
            Job.queue_id == queue.id,
            Job.status.in_([JobStatus.failed, JobStatus.retrying]),
        ).scalar() or 0
        dlq_count = db.query(func.count(DLQEntry.id)).filter(
            DLQEntry.queue_id == queue.id
        ).scalar() or 0
        return {
            "depth": depth,
            "in_flight": in_flight,
            "completed_count": completed_count,
            "failed_count": failed_count,
            "dlq_count": dlq_count,
        }

    @staticmethod
    def list_queues(db: Session, project_id: str, org_id: str) -> List[Queue]:
        project = db.query(Project).filter(
            Project.id == project_id, Project.org_id == org_id
        ).first()
        if not project:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={"code": "NOT_FOUND", "message": "Project not found", "details": {}},
            )
        return db.query(Queue).filter(Queue.project_id == project_id).all()

    @staticmethod
    def create_queue(db: Session, data: QueueCreate, org_id: str) -> Queue:
        project = db.query(Project).filter(
            Project.id == data.project_id, Project.org_id == org_id
        ).first()
        if not project:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={"code": "NOT_FOUND", "message": "Project not found", "details": {}},
            )
        queue = Queue(
            id=uuid.uuid4(),
            name=data.name,
            project_id=data.project_id,
            priority=data.priority,
            concurrency_limit=data.concurrency_limit,
            retry_policy_id=data.retry_policy_id,
        )
        db.add(queue)
        db.commit()
        db.refresh(queue)
        return queue

    @staticmethod
    def update_queue(db: Session, queue_id: str, data: QueueUpdate, org_id: str) -> Queue:
        queue = QueueService._get_queue_with_org_check(db, queue_id, org_id)
        for field, value in data.model_dump(exclude_unset=True).items():
            setattr(queue, field, value)
        db.commit()
        db.refresh(queue)
        return queue

    @staticmethod
    def pause_queue(db: Session, queue_id: str, org_id: str) -> Queue:
        queue = QueueService._get_queue_with_org_check(db, queue_id, org_id)
        queue.is_paused = True
        db.commit()
        db.refresh(queue)
        return queue

    @staticmethod
    def resume_queue(db: Session, queue_id: str, org_id: str) -> Queue:
        queue = QueueService._get_queue_with_org_check(db, queue_id, org_id)
        queue.is_paused = False
        db.commit()
        db.refresh(queue)
        return queue

    @staticmethod
    def delete_queue(db: Session, queue_id: str, org_id: str) -> None:
        queue = QueueService._get_queue_with_org_check(db, queue_id, org_id)
        db.delete(queue)
        db.commit()

    @staticmethod
    def get_retry_policy(db: Session, queue_id: str, org_id: str) -> Optional[RetryPolicy]:
        queue = QueueService._get_queue_with_org_check(db, queue_id, org_id)
        if not queue.retry_policy_id:
            return None
        return db.query(RetryPolicy).filter(RetryPolicy.id == queue.retry_policy_id).first()

    @staticmethod
    def upsert_retry_policy(db: Session, queue_id: str, data: RetryPolicyCreate, org_id: str) -> RetryPolicy:
        queue = QueueService._get_queue_with_org_check(db, queue_id, org_id)
        if queue.retry_policy_id:
            policy = db.query(RetryPolicy).filter(RetryPolicy.id == queue.retry_policy_id).first()
            if policy:
                for field, value in data.model_dump(exclude_unset=True).items():
                    setattr(policy, field, value)
                db.commit()
                db.refresh(policy)
                return policy
        # Create new
        policy = RetryPolicy(id=uuid.uuid4(), **data.model_dump())
        db.add(policy)
        db.flush()
        queue.retry_policy_id = policy.id
        db.commit()
        db.refresh(policy)
        return policy
