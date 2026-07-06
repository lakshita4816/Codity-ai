# Entity Relationship Diagram

```mermaid
erDiagram
    Users ||--o{ OrganizationMemberships : "belongs to"
    Organizations ||--o{ OrganizationMemberships : "has"
    Organizations ||--o{ Projects : "owns"
    Projects ||--o{ Queues : "groups"
    Queues ||--o{ Jobs : "contains"
    Queues ||--o{ ScheduledJobs : "has cron definitions"
    RetryPolicies ||--o{ Queues : "default policy for"
    RetryPolicies ||--o{ Jobs : "overrides policy for"
    Jobs ||--o{ JobExecutions : "has attempts"
    Jobs ||--o| DLQEntries : "may end up in"
    Workers ||--o{ JobExecutions : "executes"
    Workers ||--o{ WorkerHeartbeats : "sends"
    JobExecutions ||--o{ JobLogs : "generates"

    Users {
        uuid id PK
        string email
        string hashed_password
        string full_name
        boolean is_active
        datetime created_at
    }

    Organizations {
        uuid id PK
        string name
        string slug
        datetime created_at
    }

    OrganizationMemberships {
        uuid id PK
        uuid user_id FK
        uuid org_id FK
        enum role
        datetime created_at
    }

    Projects {
        uuid id PK
        uuid org_id FK
        string name
        string description
        datetime created_at
    }

    RetryPolicies {
        uuid id PK
        string name
        enum strategy
        int max_attempts
        int base_delay_seconds
        int max_delay_seconds
        boolean jitter
    }

    Queues {
        uuid id PK
        uuid project_id FK
        uuid retry_policy_id FK
        string name
        int priority
        int concurrency_limit
        boolean is_paused
    }

    Jobs {
        uuid id PK
        uuid queue_id FK
        uuid retry_policy_id FK
        uuid claimed_by FK
        json payload
        enum status
        int priority
        string idempotency_key
        string batch_id
        datetime scheduled_at
        datetime claimed_at
        datetime lease_expires_at
        int attempt_number
        int max_attempts
        string correlation_id
    }

    ScheduledJobs {
        uuid id PK
        uuid queue_id FK
        string name
        string cron_expression
        json payload
        boolean is_active
        datetime next_fire_at
    }

    Workers {
        uuid id PK
        string name
        int concurrency
        enum status
        datetime last_heartbeat_at
        json metadata
    }

    WorkerHeartbeats {
        uuid id PK
        uuid worker_id FK
        int load
        datetime timestamp
    }

    JobExecutions {
        uuid id PK
        uuid job_id FK
        uuid worker_id FK
        int attempt_number
        enum status
        datetime started_at
        datetime completed_at
        int duration_ms
        string error_message
    }

    JobLogs {
        uuid id PK
        uuid job_id FK
        uuid execution_id FK
        string level
        text message
        string correlation_id
        datetime created_at
    }

    DLQEntries {
        uuid id PK
        uuid job_id FK
        uuid queue_id FK
        text reason
        datetime created_at
        datetime requeued_at
    }
```
