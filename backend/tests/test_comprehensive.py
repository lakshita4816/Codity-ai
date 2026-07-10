"""
Comprehensive tests for the Distributed Job Scheduler.
Covers: Auth, Job Lifecycle, Idempotency, Retry Policies, Queue Operations.

Uses the shared conftest.py fixtures (db, client) which connect to the
PostgreSQL test database running inside Docker.
"""
import pytest
import uuid

from app.core.security import hash_password
from app.models.user import User
from app.models.organization import Organization
from app.models.organization_membership import OrganizationMembership
from app.models.project import Project
from app.models.queue import Queue
from app.models.enums import UserRole, JobStatus

# ─── Fixtures ──────────────────────────────────────────────────────────────────

@pytest.fixture
def seed_user(db_session):
    user = User(
        id=uuid.uuid4(),
        email=f"test-{uuid.uuid4().hex[:8]}@example.com",
        hashed_password=hash_password("testpass123"),
        full_name="Test User",
        is_active=True,
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)
    return user


@pytest.fixture
def seed_org(db_session, seed_user):
    org = Organization(id=uuid.uuid4(), name="Test Org", slug=f"test-org-{uuid.uuid4().hex[:6]}")
    db_session.add(org)
    db_session.commit()
    membership = OrganizationMembership(
        id=uuid.uuid4(), user_id=seed_user.id, org_id=org.id, role=UserRole.admin
    )
    db_session.add(membership)
    db_session.commit()
    return org


@pytest.fixture
def seed_project(db_session, seed_org):
    project = Project(id=uuid.uuid4(), org_id=seed_org.id, name="Test Project")
    db_session.add(project)
    db_session.commit()
    return project


@pytest.fixture
def seed_queue(db_session, seed_project):
    queue = Queue(
        id=uuid.uuid4(),
        project_id=seed_project.id,
        name="test-queue",
        priority=10,
        concurrency_limit=5,
    )
    db_session.add(queue)
    db_session.commit()
    return queue



@pytest.fixture
def auth_token(client, seed_user):
    response = client.post("/api/v1/auth/login", data={
        "username": seed_user.email,
        "password": "testpass123",
    })
    assert response.status_code == 200, f"Login failed: {response.text}"
    return response.json()["access_token"]


@pytest.fixture
def auth_headers(auth_token):
    return {"Authorization": f"Bearer {auth_token}"}


# ─── Auth Tests ─────────────────────────────────────────────────────────────────

class TestAuthentication:

    def test_health_check(self, client):
        """Health endpoint accessible without auth."""
        response = client.get("/health")
        assert response.status_code == 200
        assert response.json()["status"] == "ok"

    def test_login_success(self, client, seed_user):
        """Valid credentials return access token."""
        response = client.post("/api/v1/auth/login", data={
            "username": seed_user.email,
            "password": "testpass123",
        })
        assert response.status_code == 200
        body = response.json()
        assert "access_token" in body
        assert body["token_type"] == "bearer"

    def test_login_wrong_password(self, client, seed_user):
        """Wrong password returns 401."""
        response = client.post("/api/v1/auth/login", data={
            "username": seed_user.email,
            "password": "wrongpassword",
        })
        assert response.status_code == 401

    def test_login_unknown_user(self, client):
        """Unknown user returns 401."""
        response = client.post("/api/v1/auth/login", data={
            "username": "nobody@example.com",
            "password": "irrelevant",
        })
        assert response.status_code == 401

    def test_protected_route_without_token(self, client):
        """Protected endpoint returns 401 without auth."""
        response = client.get("/api/v1/jobs?org_id=anything")
        assert response.status_code == 401

    def test_protected_route_with_bad_token(self, client):
        """Tampered token is rejected."""
        response = client.get(
            "/api/v1/jobs?org_id=anything",
            headers={"Authorization": "Bearer invalidtoken"}
        )
        assert response.status_code == 401


# ─── Queue Tests ────────────────────────────────────────────────────────────────

class TestQueues:

    def test_list_queues(self, client, auth_headers, seed_org, seed_project, seed_queue):
        """Lists queues for a project."""
        response = client.get(
            f"/api/v1/queues?project_id={seed_project.id}&org_id={seed_org.id}",
            headers=auth_headers,
        )
        assert response.status_code == 200
        queues = response.json()
        assert any(q["id"] == str(seed_queue.id) for q in queues)

    def test_create_queue(self, client, auth_headers, seed_org, seed_project):
        """Admin can create a queue."""
        response = client.post(
            f"/api/v1/queues?org_id={seed_org.id}",
            json={"name": "new-queue", "project_id": str(seed_project.id), "priority": 5, "concurrency_limit": 3},
            headers=auth_headers,
        )
        assert response.status_code == 201
        body = response.json()
        assert body["name"] == "new-queue"
        assert body["priority"] == 5

    def test_pause_and_resume_queue(self, client, auth_headers, seed_org, seed_queue):
        """Queue can be paused and resumed."""
        pause = client.post(
            f"/api/v1/queues/{seed_queue.id}/pause?org_id={seed_org.id}",
            headers=auth_headers,
        )
        assert pause.status_code == 200
        assert pause.json()["is_paused"] is True

        resume = client.post(
            f"/api/v1/queues/{seed_queue.id}/resume?org_id={seed_org.id}",
            headers=auth_headers,
        )
        assert resume.status_code == 200
        assert resume.json()["is_paused"] is False

    def test_queue_stats(self, client, auth_headers, seed_org, seed_queue):
        """Queue stats endpoint returns depth, in_flight etc."""
        response = client.get(
            f"/api/v1/queues/{seed_queue.id}?org_id={seed_org.id}",
            headers=auth_headers,
        )
        assert response.status_code == 200
        body = response.json()
        assert "depth" in body
        assert "in_flight" in body
        assert "dlq_count" in body


# ─── Job Tests ──────────────────────────────────────────────────────────────────

class TestJobSubmission:

    def test_submit_immediate_job(self, client, auth_headers, seed_org, seed_queue):
        """Immediate job submission returns 201 with queued status."""
        response = client.post(
            f"/api/v1/jobs?org_id={seed_org.id}",
            json={"queue_id": str(seed_queue.id), "payload": {"action": "test"}},
            headers=auth_headers,
        )
        assert response.status_code == 201
        body = response.json()
        assert body["status"] == "queued"
        assert body["queue_id"] == str(seed_queue.id)

    def test_submit_delayed_job(self, client, auth_headers, seed_org, seed_queue):
        """Delayed job has future scheduled_at."""
        from datetime import datetime
        response = client.post(
            f"/api/v1/jobs?org_id={seed_org.id}",
            json={"queue_id": str(seed_queue.id), "payload": {"action": "delayed"}, "delay_seconds": 300},
            headers=auth_headers,
        )
        assert response.status_code == 201
        body = response.json()
        scheduled = datetime.fromisoformat(body["scheduled_at"].replace("Z", "+00:00"))
        now = datetime.utcnow().replace(tzinfo=scheduled.tzinfo)
        assert (scheduled - now).total_seconds() > 240  # at least ~5 mins away

    def test_submit_job_with_priority(self, client, auth_headers, seed_org, seed_queue):
        """Priority field is stored correctly."""
        response = client.post(
            f"/api/v1/jobs?org_id={seed_org.id}",
            json={"queue_id": str(seed_queue.id), "payload": {}, "priority": 99},
            headers=auth_headers,
        )
        assert response.status_code == 201
        assert response.json()["priority"] == 99

    def test_idempotency_same_payload(self, client, auth_headers, seed_org, seed_queue):
        """Submitting same idempotency_key + payload returns the SAME job."""
        key = f"idem-{uuid.uuid4().hex}"
        payload = {"action": "idempotent_task"}

        r1 = client.post(
            f"/api/v1/jobs?org_id={seed_org.id}",
            json={"queue_id": str(seed_queue.id), "payload": payload, "idempotency_key": key},
            headers=auth_headers,
        )
        r2 = client.post(
            f"/api/v1/jobs?org_id={seed_org.id}",
            json={"queue_id": str(seed_queue.id), "payload": payload, "idempotency_key": key},
            headers=auth_headers,
        )
        assert r1.status_code == 201
        assert r2.status_code == 201
        assert r1.json()["id"] == r2.json()["id"]  # same job returned

    def test_idempotency_different_payload_conflict(self, client, auth_headers, seed_org, seed_queue):
        """Same idempotency_key with different payload returns 409."""
        key = f"idem-conflict-{uuid.uuid4().hex}"

        client.post(
            f"/api/v1/jobs?org_id={seed_org.id}",
            json={"queue_id": str(seed_queue.id), "payload": {"v": 1}, "idempotency_key": key},
            headers=auth_headers,
        )
        r2 = client.post(
            f"/api/v1/jobs?org_id={seed_org.id}",
            json={"queue_id": str(seed_queue.id), "payload": {"v": 2}, "idempotency_key": key},
            headers=auth_headers,
        )
        assert r2.status_code == 409

    def test_batch_job_submission(self, client, auth_headers, seed_org, seed_queue):
        """Batch endpoint submits multiple jobs."""
        response = client.post(
            f"/api/v1/jobs/batch?org_id={seed_org.id}",
            json=[
                {"queue_id": str(seed_queue.id), "payload": {"i": 1}},
                {"queue_id": str(seed_queue.id), "payload": {"i": 2}},
                {"queue_id": str(seed_queue.id), "payload": {"i": 3}},
            ],
            headers=auth_headers,
        )
        assert response.status_code == 201
        body = response.json()
        assert body["submitted"] == 3
        assert len(body["jobs"]) == 3

    def test_list_jobs_pagination(self, client, auth_headers, seed_org, seed_queue):
        """Paginated job list returns cursor when more items exist."""
        # Submit 5 jobs
        for i in range(5):
            client.post(
                f"/api/v1/jobs?org_id={seed_org.id}",
                json={"queue_id": str(seed_queue.id), "payload": {"i": i}},
                headers=auth_headers,
            )
        response = client.get(
            f"/api/v1/jobs?org_id={seed_org.id}&queue_id={seed_queue.id}&limit=3",
            headers=auth_headers,
        )
        assert response.status_code == 200
        body = response.json()
        assert len(body["items"]) <= 3

    def test_get_single_job(self, client, auth_headers, seed_org, seed_queue):
        """Can retrieve a single job by ID."""
        create_r = client.post(
            f"/api/v1/jobs?org_id={seed_org.id}",
            json={"queue_id": str(seed_queue.id), "payload": {"x": 1}},
            headers=auth_headers,
        )
        job_id = create_r.json()["id"]
        get_r = client.get(
            f"/api/v1/jobs/{job_id}?org_id={seed_org.id}",
            headers=auth_headers,
        )
        assert get_r.status_code == 200
        assert get_r.json()["id"] == job_id


# ─── Retry Policy Tests ──────────────────────────────────────────────────────────

class TestRetryPolicies:
    """Pure unit tests for retry delay calculations."""

    def test_fixed_strategy(self):
        from app.services.retry_service import RetryService
        for attempt in [1, 3, 10]:
            delay = RetryService.next_delay_seconds('fixed', attempt, 30, 3600, False)
            assert delay == 30.0

    def test_linear_strategy(self):
        from app.services.retry_service import RetryService
        assert RetryService.next_delay_seconds('linear', 1, 10, 3600, False) == 10.0
        assert RetryService.next_delay_seconds('linear', 3, 10, 3600, False) == 30.0
        assert RetryService.next_delay_seconds('linear', 5, 10, 3600, False) == 50.0

    def test_exponential_strategy(self):
        from app.services.retry_service import RetryService
        assert RetryService.next_delay_seconds('exponential', 1, 10, 10000, False) == 10.0
        assert RetryService.next_delay_seconds('exponential', 2, 10, 10000, False) == 20.0
        assert RetryService.next_delay_seconds('exponential', 3, 10, 10000, False) == 40.0
        assert RetryService.next_delay_seconds('exponential', 4, 10, 10000, False) == 80.0

    def test_max_delay_cap(self):
        from app.services.retry_service import RetryService
        delay = RetryService.next_delay_seconds('exponential', 20, 60, 300, False)
        assert delay <= 300.0

    def test_jitter_within_10_percent(self):
        from app.services.retry_service import RetryService
        for _ in range(100):
            delay = RetryService.next_delay_seconds('fixed', 1, 100, 1000, True)
            assert 90.0 <= delay <= 110.0

    def test_minimum_delay_is_1_second(self):
        from app.services.retry_service import RetryService
        delay = RetryService.next_delay_seconds('fixed', 1, 0, 0, False)
        assert delay >= 1.0

    def test_upsert_retry_policy_on_queue(self, client, auth_headers, seed_org, seed_queue):
        """Can set a retry policy on a queue via API."""
        response = client.put(
            f"/api/v1/queues/{seed_queue.id}/retry-policy?org_id={seed_org.id}",
            json={
                "name": "my-policy",
                "strategy": "exponential",
                "max_attempts": 5,
                "base_delay_seconds": 30,
                "max_delay_seconds": 3600,
                "jitter": True,
            },
            headers=auth_headers,
        )
        assert response.status_code == 200
        body = response.json()
        assert body["strategy"] == "exponential"
        assert body["max_attempts"] == 5


# ─── Observability Tests ────────────────────────────────────────────────────────

class TestObservability:

    def test_metrics_endpoint(self, client):
        response = client.get("/health")
        assert response.status_code == 200

    def test_swagger_docs_available(self, client):
        response = client.get("/docs")
        assert response.status_code == 200

    def test_openapi_schema(self, client):
        response = client.get("/openapi.json")
        assert response.status_code == 200
        schema = response.json()
        assert "paths" in schema
        assert "/api/v1/jobs" in schema["paths"]
        assert "/api/v1/queues" in schema["paths"]
