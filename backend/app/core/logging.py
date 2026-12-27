"""Structured request logging with secret and PII redaction."""

from __future__ import annotations

import logging
import re
import time
import uuid

from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint

logger = logging.getLogger("twiggy.http")
# Prevent third-party HTTP client INFO logs from echoing upstream query/endpoint details
logging.getLogger("httpx").setLevel(logging.WARNING)
logging.getLogger("httpcore").setLevel(logging.WARNING)

_SENSITIVE_HEADERS = frozenset({"authorization", "cookie", "set-cookie", "x-csrf-token", "x-goog-api-key", "x-group-token"})
_SECRET_PATTERNS = (
    (re.compile(r"(Bearer\s+)[A-Za-z0-9._-]+", re.IGNORECASE), r"\1[REDACTED]"),
    (re.compile(r"(twg_[a-z]+_)[A-Za-z0-9_-]+"), r"\1[REDACTED]"),
    (re.compile(r"AQ\.[A-Za-z0-9_-]{8,}"), "[REDACTED_API_KEY]"),
    (re.compile(r"(postgresql(?:\+\w+)?://[^:\s]+:)[^@\s]+(@)"), r"\1[REDACTED]\2"),
    (re.compile(r"([?&]key=)[^&\s]+", re.IGNORECASE), r"\1[REDACTED]"),
)


def redact_sensitive(text: str) -> str:
    """Scrub bearer tokens, API keys, and DB passwords from log/diagnostic strings."""
    cleaned = text
    for pat, repl in _SECRET_PATTERNS:
        cleaned = pat.sub(repl, cleaned)
    return cleaned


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
