from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.config import settings
from app.core.middleware import CorrelationIDMiddleware
from app.core.exceptions import (
    http_exception_handler,
    validation_exception_handler,
    generic_exception_handler,
)
from app.routers import (
    auth,
    organizations,
    projects,
    queues,
    jobs,
    scheduled_jobs,
    dlq,
    workers,
    health,
)

app = FastAPI(
    title="Distributed Job Scheduler",
    description="A robust distributed job scheduling and queueing system",
    version="1.0.0",
)

# Middleware
app.add_middleware(CorrelationIDMiddleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["X-Correlation-ID"],
)

from prometheus_client import make_asgi_app

# Exception Handlers
app.add_exception_handler(StarletteHTTPException, http_exception_handler)
app.add_exception_handler(RequestValidationError, validation_exception_handler)
app.add_exception_handler(Exception, generic_exception_handler)

# Metrics
metrics_app = make_asgi_app()
app.mount("/api/v1/metrics", metrics_app)

# Routers
app.include_router(health.router)
app.include_router(auth.router, prefix="/api/v1")
app.include_router(organizations.router, prefix="/api/v1")
app.include_router(projects.router, prefix="/api/v1")
app.include_router(queues.router, prefix="/api/v1")
app.include_router(jobs.router, prefix="/api/v1")
app.include_router(scheduled_jobs.router, prefix="/api/v1")
app.include_router(dlq.router, prefix="/api/v1")
app.include_router(workers.router, prefix="/api/v1")
