from fastapi import HTTPException, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse


def _get_correlation_id(request: Request) -> str:
    return getattr(request.state, "correlation_id", "")


async def http_exception_handler(request: Request, exc: HTTPException) -> JSONResponse:
    if isinstance(exc.detail, dict):
        content = exc.detail
    else:
        content = {"code": "HTTP_ERROR", "message": str(exc.detail), "details": {}}
    return JSONResponse(
        status_code=exc.status_code,
        content=content,
        headers={"X-Correlation-ID": _get_correlation_id(request)},
    )


async def validation_exception_handler(request: Request, exc: RequestValidationError) -> JSONResponse:
    import json

    def _make_serializable(obj):
        if isinstance(obj, bytes):
            return obj.decode(errors="replace")
        if isinstance(obj, dict):
            return {k: _make_serializable(v) for k, v in obj.items()}
        if isinstance(obj, list):
            return [_make_serializable(i) for i in obj]
        return obj

    errors = _make_serializable(exc.errors())
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={
            "code": "VALIDATION_ERROR",
            "message": "Request validation failed",
            "details": {"errors": errors},
        },
        headers={"X-Correlation-ID": _get_correlation_id(request)},
    )


async def generic_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "code": "INTERNAL_ERROR",
            "message": "An unexpected error occurred",
            "details": {},
        },
        headers={"X-Correlation-ID": _get_correlation_id(request)},
    )


# Helper raise functions for consistent error responses
def raise_not_found(message: str = "Not found") -> None:
    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail={"code": "NOT_FOUND", "message": message, "details": {}},
    )


def raise_forbidden(message: str = "Forbidden") -> None:
    raise HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail={"code": "FORBIDDEN", "message": message, "details": {}},
    )


def raise_conflict(message: str = "Conflict") -> None:
    raise HTTPException(
        status_code=status.HTTP_409_CONFLICT,
        detail={"code": "CONFLICT", "message": message, "details": {}},
    )


def raise_bad_request(message: str = "Bad request") -> None:
    raise HTTPException(
        status_code=status.HTTP_400_BAD_REQUEST,
        detail={"code": "BAD_REQUEST", "message": message, "details": {}},
    )
