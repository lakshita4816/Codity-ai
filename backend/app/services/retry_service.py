import random
from sqlalchemy.orm import Session

from app.models.retry_policy import RetryPolicy
from app.models.queue import Queue


class RetryService:

    @staticmethod
    def next_delay_seconds(
        strategy: str,
        attempt: int,
        base_delay: int,
        max_delay: int,
        jitter: bool,
    ) -> float:
        """Pure function: compute retry delay with no I/O or side effects."""
        if strategy == "fixed":
            delay = float(base_delay)
        elif strategy == "linear":
            delay = float(base_delay * attempt)
        else:  # exponential
            delay = float(min(base_delay * (2 ** (attempt - 1)), max_delay))

        if jitter:
            jitter_range = delay * 0.1
            delay += random.uniform(-jitter_range, jitter_range)

        return max(1.0, min(delay, float(max_delay)))

    @staticmethod
    def get_effective_policy(db: Session, job) -> dict:
        """
        Returns effective retry policy dict for a job.
        Priority: job-level override > queue-level policy > defaults.
        """
        # 1. Job-level retry policy override
        if job.retry_policy_id:
            policy = db.query(RetryPolicy).filter(RetryPolicy.id == job.retry_policy_id).first()
            if policy:
                return {
                    "strategy": policy.strategy,
                    "max_attempts": policy.max_attempts,
                    "base_delay_seconds": policy.base_delay_seconds,
                    "max_delay_seconds": policy.max_delay_seconds,
                    "jitter": policy.jitter,
                }

        # 2. Queue-level retry policy
        queue = db.query(Queue).filter(Queue.id == job.queue_id).first()
        if queue and queue.retry_policy_id:
            policy = db.query(RetryPolicy).filter(RetryPolicy.id == queue.retry_policy_id).first()
            if policy:
                return {
                    "strategy": policy.strategy,
                    "max_attempts": policy.max_attempts,
                    "base_delay_seconds": policy.base_delay_seconds,
                    "max_delay_seconds": policy.max_delay_seconds,
                    "jitter": policy.jitter,
                }

        # 3. Defaults (job.max_attempts if set, else 3)
        max_attempts = job.max_attempts if job.max_attempts is not None else 3
        return {
            "strategy": "exponential",
            "max_attempts": max_attempts,
            "base_delay_seconds": 60,
            "max_delay_seconds": 3600,
            "jitter": True,
        }
