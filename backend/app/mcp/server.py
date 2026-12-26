"""ASGI mounting and stateless Streamable HTTP lifecycle management for `/mcp`."""

from __future__ import annotations

from mcp.server.streamable_http_manager import StreamableHTTPSessionManager
from starlette.types import Receive, Scope, Send

from app.mcp.auth import MCPAuthMiddleware
from app.mcp.tools import build_mcp_server


class MCPASGIEndpoint:
    """Stateless Streamable HTTP ASGI handler that works with or without FastAPI lifespan."""

    def __init__(self) -> None:
        self.mcp = build_mcp_server()
        self.session_manager = StreamableHTTPSessionManager(
            app=self.mcp._mcp_server,
            event_store=None,
            json_response=True,
            stateless=True,
            security_settings=self.mcp.settings.transport_security,
        )
        self._protected_app = MCPAuthMiddleware(self._dispatch)

    async def _dispatch(self, scope: Scope, receive: Receive, send: Send) -> None:
        if self.session_manager._task_group is not None:
            await self.session_manager.handle_request(scope, receive, send)
            return

        # Serverless or lifespan-less ASGI test runners use a clean per-request manager
        fallback_mgr = StreamableHTTPSessionManager(
            app=self.mcp._mcp_server,
            event_store=None,
            json_response=True,
            stateless=True,
            security_settings=self.mcp.settings.transport_security,
        )
        async with fallback_mgr.run():
            await fallback_mgr.handle_request(scope, receive, send)

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        await self._protected_app(scope, receive, send)


def create_mcp_endpoint() -> MCPASGIEndpoint:
    """Instantiate a fresh MCPASGIEndpoint paired cleanly with a FastAPI app lifecycle."""
    return MCPASGIEndpoint()
