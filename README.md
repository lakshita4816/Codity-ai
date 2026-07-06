# Distributed Job Scheduler

**Author:** Amit Chauhan  
**Registration No.:** RA2311004010332 
**Branch:** ECE  
**Institution:** SRM Institute of Science and Technology, Kattankulathur  

---

## Overview

The **Distributed Job Scheduler** is a production-inspired, highly concurrent job scheduling platform. It reliably executes asynchronous background jobs across multiple worker instances, complete with atomic claiming, configurable retry policies, dead-letter queue (DLQ) handling, worker health tracking, and a live operational web dashboard. 

This project fulfills all the requirements set forth in the Codity.ai Distributed Job Scheduler internship assignment.

## Features

- **Multi-Tenant Architecture:** Secure isolation using Organization and Project-level boundaries.
- **Queue Management:** Configurable priorities, concurrency limits, and pause/resume capabilities.
- **Job Types Supported:** Immediate, Delayed, Scheduled, Cron (Recurring), and Batch jobs.
- **Atomic Execution:** `SELECT ... FOR UPDATE SKIP LOCKED` guarantees jobs are never double-claimed by competing workers.
- **Robust Retry Strategies:** Supports Fixed, Linear, and Exponential backoff (with Jitter) retry policies.
- **Graceful Failure Handling:** Lease-based heartbeat tracking re-queues jobs if a worker unexpectedly crashes. Unrecoverable jobs are eventually routed to a Dead Letter Queue (DLQ).
- **Observability:** Comprehensive logging, worker status monitoring, and real-time execution dashboards.

---

## Deliverables & Documentation

The assignment's required deliverables have been implemented and documented thoroughly:

1. **Architecture & Design:** See [`docs/DESIGN_DECISIONS.md`](./docs/DESIGN_DECISIONS.md) for a detailed write-up on trade-offs (e.g., PostgreSQL locking vs. Redis).
2. **Database ER Diagram:** See [`docs/er-diagram.md`](./docs/er-diagram.md) for the complete relational schema.
3. **API Documentation:** Interactive Swagger UI is automatically generated and accessible at `http://localhost:8000/docs` when the backend is running.
4. **Automated Testing:** Concurrency and reliability tests can be found in `backend/tests/`.

---

## Setup & Run Instructions

This project is fully containerized using Docker. To spin up the entire application (PostgreSQL Database, FastAPI Backend, React Frontend, and Worker nodes), follow these steps:

### Prerequisites
- Docker and Docker Compose installed.

### 1. Environment Setup
Create a `.env` file in the root directory (you can copy the `.env.example` file if available) or simply rely on the default configurations embedded in the docker-compose file.

### 2. Launch the Application
Run the following command in the root of the project to build and start the containers:
```bash
docker compose up -d --build
```

### 3. Access the Services
- **Web Dashboard:** Open [http://localhost:3000](http://localhost:3000) in your browser.
- **Backend API:** Base URL is `http://localhost:8000`.
- **API Documentation (Swagger UI):** Open [http://localhost:8000/docs](http://localhost:8000/docs).

### Default Credentials (if applicable)
Use the web dashboard to register a new User and Organization to begin configuring queues and submitting jobs.

---

## System Architecture

```text
                    +----------------------+
                    |   React Dashboard    |
                    +----------+-----------+
                               |
                         REST API / JWT
                               |
                               ▼
                    +----------------------+
                    |    FastAPI Backend   |
                    |  Auth | Org/Project  |
                    |  Queue | Job Service |
                    |  Cron Scheduler Tick |
                    |  Worker Manager      |
                    +----------+-----------+
                               |
                               ▼
                    +----------------------+
                    |     PostgreSQL       |
                    |  source of truth —   |
                    |  atomic claim, state |
                    |  transitions, all    |
                    |  metadata            |
                    +----------+-----------+
                               |
                               ▼
                 +------------------------------+
                 |   Worker Pool (N processes)  |
                 |  poll → claim → execute →    |
                 |  heartbeat → complete/retry  |
                 +------------------------------+
```

## Testing

To run the automated tests, execute the following command against the API container:
```bash
docker exec -it jobscheduler_api pytest
```
*Note: Ensure the database is up and running before executing the test suite.*

---
*Developed for the Codity.ai Internship Assignment.*
