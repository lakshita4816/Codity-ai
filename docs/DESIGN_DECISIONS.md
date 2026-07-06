# Design Decisions & Trade-offs

This document outlines the major architectural and technical design decisions made while building the Distributed Job Scheduler.

## Database and Concurrency

| Decision | Why | Trade-off accepted |
|---|---|---|
| **Postgres `SELECT ... FOR UPDATE SKIP LOCKED`** | Job claiming and state transitions stay transactionally consistent by construction — no dual-write problem between an external broker (like Redis) and the database, reducing distributed components. | Lower ceiling on raw claim throughput than a dedicated memory broker at extreme scale (100K+ jobs/sec). Acceptable since correctness and explainability matter more here. |
| **A single polling scheduler tick** | Used for cron/recurring jobs rather than a distributed consensus algorithm. It is much simpler to reason about and test correctly. | At higher scale, running more than one scheduler instance would double-fire cron jobs. The fix (a Postgres advisory lock) is a known extension. |
| **Lease + heartbeat-based failure detection** | Postgres holds the single source of truth for jobs and workers. A dedicated sweep interval detects stale workers and requeues leased jobs, ensuring jobs are never lost in worker crashes. | Failure detection latency is bounded by the sweep interval (e.g., 5-10s). It is not instant, which is acceptable for asynchronous background jobs. |
| **Synchronous request handling in the API** | The actual bottleneck in this system is DB lock contention during concurrent claiming, not web-layer request concurrency. Async I/O doesn't significantly impact job processing correctness. | Slightly lower raw request throughput ceiling than a fully async DB driver stack. |

## Data Modeling

1. **UUID Primary Keys**: Used across all tables. They offer distributed ID generation without sequence coordination, and safely expose IDs in API URLs without leaking row-creation velocity or scale.
2. **Cascading Deletes vs. Restricts**: 
   - `ON DELETE CASCADE` is heavily used from Organizations down to Queues and Jobs. Tearing down a tenant completely clears its footprint.
   - `ON DELETE RESTRICT` on `JobExecution.worker_id`. Execution history must survive a worker being deregistered so auditing ("which worker failed this job?") is still possible.
3. **Denormalization in Job Logs**: The `job_logs` table stores an explicit `job_id` rather than only `execution_id`. This append-only table expects high write volume. Fetching logs by `job_id` bypasses join costs.
4. **Idempotency via DB Constraint**: Uniqueness is strictly enforced at the schema level (`queue_id`, `idempotency_key`), preventing race conditions during duplicate submission handling.

## Job Lifecycle

- **Deferred Deletions**: Dead letter queue entries (`dlq_entries`) are utilized instead of deleting failed jobs. This permits a manual "requeue" process for investigation.
- **Jittered Backoff**: Exponential backoff incorporates a random jitter. This ensures that large batches of failing dependencies do not trigger "thundering herds" that DDoS external APIs once the downstream dependency recovers.

## Deferred / Bonus Features

- **Distributed Locking / Multi-instance Schedulers**: Can be introduced later using PostgreSQL advisory locks.
- **Role-based Access Control (RBAC)**: Currently implemented as Organization/Developer vs Admin roles. Can be extended to granular scopes.
- **Queue Sharding / Partitioning**: `jobs` and `job_logs` tables will grow unboundedly. Future work involves partitioning these tables by time window (e.g., weekly chunks).
