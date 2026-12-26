"""Bearer authentication, Origin validation, and rate limiting for `/mcp`."""

from __future__ import annotations

import uuid
from contextvars import ContextVar
from urllib.parse import urlparse

from starlette.requests import Request
from starlette.responses import JSONResponse
from starlette.types import ASGIApp, Receive, Scope, Send

from app.core.config import Settings, get_settings
from app.core.errors import AppError
from app.core.rate_limit import enforce_rate_limit
from app.db.session import get_async_sessionmaker
from app.services.auth_service import resolve_user_by_raw_token

current_mcp_user_id: ContextVar[uuid.UUID | None] = ContextVar("current_mcp_user_id", default=None)
current_mcp_token_id: ContextVar[uuid.UUID | None] = ContextVar("current_mcp_token_id", default=None)

_DEV_INSPECTOR_ORIGINS = frozenset(
    {
        "http://localhost:6274",
        "http://127.0.0.1:6274",
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:8000",
        "http://127.0.0.1:8000",
    }
)


def is_allowed_mcp_origin(origin: str, settings: Settings) -> bool:
    """Enforce MCP Streamable HTTP Origin allowlist when an Origin header is sent."""
    norm = origin.strip().rstrip("/").lower()
    allowed = {o.strip().rstrip("/").lower() for o in settings.cors_origin_list}
    parsed_base = urlparse(settings.app_base_url)
    if parsed_base.scheme and parsed_base.netloc:
        allowed.add(f"{parsed_base.scheme}://{parsed_base.netloc}".lower())
    if settings.environment != "production":
        allowed.update(_DEV_INSPECTOR_ORIGINS)
    return norm in allowed


def _mcp_error_response(
    *,
    status_code: int,
    code: str,
    message: str,
    request_id: str,
    headers: dict[str, str] | None = None,
) -> JSONResponse:
    hdrs = dict(headers or {})
    if status_code == 401 and "WWW-Authenticate" not in hdrs:
        hdrs["WWW-Authenticate"] = "Bearer"
    return JSONResponse(
        status_code=status_code,
        content={
            "error": {
                "code": code,
                "message": message,
                "field": None,
                "suggestion": None,
                "request_id": request_id,
                "details": {},
            }
        },
        headers=hdrs,
    )


class MCPAuthMiddleware:
    """ASGI wrapper validating Origin, Bearer token hash, and rate limit before `/mcp` dispatch."""

    def __init__(self, app: ASGIApp) -> None:
        self._app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self._app(scope, receive, send)
            return

        request = Request(scope, receive=receive)
        settings = get_settings()
        req_id = getattr(request.state, "request_id", None) or "req_mcp"

        origin = request.headers.get("origin")
        if origin and not is_allowed_mcp_origin(origin, settings):
            resp = _mcp_error_response(
                status_code=403,
                code="ORIGIN_DENIED",
                message="Request Origin is not allowed on /mcp.",
                request_id=req_id,
            )
            await resp(scope, receive, send)
            return

        auth_header = request.headers.get("authorization", "")
        if not auth_header.startswith("Bearer "):
            resp = _mcp_error_response(
                status_code=401,
                code="AUTH_REQUIRED",
                message="Authorization: Bearer <token> is required for /mcp.",
                request_id=req_id,
            )
            await resp(scope, receive, send)
            return

        raw_token = auth_header[len("Bearer ") :].strip()
        if not raw_token:
            resp = _mcp_error_response(
                status_code=401,
                code="AUTH_REQUIRED",
                message="Missing bearer token.",
                request_id=req_id,
            )
            await resp(scope, receive, send)
            return

        session_factory = get_async_sessionmaker()
        try:
            async with session_factory() as db:
                user, _, token_row = await resolve_user_by_raw_token(db, raw_token)
                await enforce_rate_limit(
                    db,
                    scope="mcp",
                    subject=f"tok:{token_row.id}",
                    limit=settings.mcp_rate_limit_per_min,
                    window_seconds=60,
                )
        except AppError as exc:
            resp = _mcp_error_response(
                status_code=exc.status_code,
                code=exc.code,
                message=exc.message,
                request_id=req_id,
                headers=exc.headers,
            )
            await resp(scope, receive, send)
            return

        u_tok = current_mcp_user_id.set(user.id)
        t_tok = current_mcp_token_id.set(token_row.id)
        try:
            await self._app(scope, receive, send)
        finally:
            current_mcp_token_id.reset(t_tok)
            current_mcp_user_id.reset(u_tok)
