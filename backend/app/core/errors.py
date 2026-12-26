"""Stable error types and FastAPI exception handlers."""

from __future__ import annotations

from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse


class AppError(Exception):
    """Structured domain or HTTP error with stable machine code."""

    def __init__(
        self,
        status_code: int,
        code: str,
        message: str,
        *,
        field: str | None = None,
        suggestion: str | None = None,
        details: dict[str, Any] | None = None,
        headers: dict[str, str] | None = None,
    ) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.code = code
        self.message = message
        self.field = field
        self.suggestion = suggestion
        self.details = details or {}
        self.headers = headers or {}


def error_payload(
    request: Request,
    *,
    code: str,
    message: str,
    field: str | None = None,
    suggestion: str | None = None,
    details: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Build standard error response envelope without exposing internal traces."""
    req_id = getattr(request.state, "request_id", None) or "req_unknown"
    return {
        "error": {
            "code": code,
            "message": message,
            "field": field,
            "suggestion": suggestion,
            "request_id": req_id,
            "details": details or {},
        }
    }


def register_exception_handlers(app: FastAPI) -> None:
    """Attach consistent JSON error handlers to FastAPI app."""

    @app.exception_handler(AppError)
    async def handle_app_error(request: Request, exc: AppError) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content=error_payload(
                request,
                code=exc.code,
                message=exc.message,
                field=exc.field,
                suggestion=exc.suggestion,
                details=exc.details,
            ),
            headers=exc.headers,
        )

    @app.exception_handler(RequestValidationError)
    async def handle_validation_error(
        request: Request,
        exc: RequestValidationError,
    ) -> JSONResponse:
        first = exc.errors()[0] if exc.errors() else {}
        loc = ".".join(str(x) for x in first.get("loc", []) if x != "body") or None
        msg = first.get("msg", "Invalid request payload.")
        return JSONResponse(
            status_code=422,
            content=error_payload(
                request,
                code="VALIDATION_ERROR",
                message=msg,
                field=loc,
                suggestion="Check the highlighted field and try again.",
            ),
        )

    @app.exception_handler(Exception)
    async def handle_unexpected_error(request: Request, exc: Exception) -> JSONResponse:
        return JSONResponse(
            status_code=500,
            content=error_payload(
                request,
                code="INTERNAL_ERROR",
                message="An unexpected server error occurred.",
                suggestion="Please try again.",
            ),
        )
