"""Structured request logging with secret and PII redaction."""

from __future__ import annotations

import logging
import time
import uuid

from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint

logger = logging.getLogger("twiggy.http")

_SENSITIVE_HEADERS = frozenset({"authorization", "cookie", "set-cookie", "x-csrf-token"})


def redact_header_value(name: str, value: str) -> str:
    """Redact sensitive authentication headers before any logging."""
    if name.lower() in _SENSITIVE_HEADERS:
        return "[REDACTED]"
    return value


class RequestContextMiddleware(BaseHTTPMiddleware):
    """Assign request_id, emit safe timing logs, and set baseline security headers."""

    async def dispatch(
        self,
        request: Request,
        call_next: RequestResponseEndpoint,
    ) -> Response:
        request_id = request.headers.get("X-Request-ID") or f"req_{uuid.uuid4().hex[:16]}"
        request.state.request_id = request_id
        t0 = time.perf_counter()

        response = await call_next(request)
        duration_ms = round((time.perf_counter() - t0) * 1000, 2)

        response.headers["X-Request-ID"] = request_id
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")

        logger.info(
            "http_request request_id=%s method=%s path=%s status=%s duration_ms=%.2f",
            request_id,
            request.method,
            request.url.path,
            response.status_code,
            duration_ms,
        )
        return response
