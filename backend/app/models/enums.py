import enum


class JobStatus(str, enum.Enum):
    queued = "queued"
    claimed = "claimed"
    running = "running"
    completed = "completed"
    failed = "failed"
    retrying = "retrying"
    dead_letter = "dead_letter"


class WorkerStatus(str, enum.Enum):
    active = "active"
    draining = "draining"
    stale = "stale"
    deregistered = "deregistered"


class RetryStrategy(str, enum.Enum):
    fixed = "fixed"
    linear = "linear"
    exponential = "exponential"


class UserRole(str, enum.Enum):
    admin = "admin"
    developer = "developer"
