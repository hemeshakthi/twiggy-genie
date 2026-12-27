"""FastAPI application entrypoint for Twiggy Genie."""

from __future__ import annotations

import asyncio
import sys
from contextlib import asynccontextmanager

from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from starlette.routing import Route

from app.api import addresses, auth, cart, chat, eval as eval_api, extras, groups, health, memory, orders, profile, restaurants, search, suggestions, tokens
from app.core.config import get_settings
from app.core.errors import register_exception_handlers
from app.core.logging import RequestContextMiddleware
from app.db.session import get_async_engine
from app.mcp.server import create_mcp_endpoint

if sys.platform == "win32":
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())


def selector_loop_factory() -> asyncio.AbstractEventLoop:
    """Return SelectorEventLoop instance for uvicorn `--loop app.main:selector_loop_factory` on Windows."""
    if sys.platform == "win32":
        return asyncio.SelectorEventLoop()
    return asyncio.new_event_loop()


def create_app() -> FastAPI:
    """Create and configure the FastAPI modular-monolith application."""
    settings = get_settings()
    mcp_endpoint = create_mcp_endpoint()

    @asynccontextmanager
    async def lifespan(_app: FastAPI):
        """Run MCP StreamableHTTP session manager and dispose async SQLAlchemy pool on shutdown."""
        async with mcp_endpoint.session_manager.run():
            yield
        await get_async_engine().dispose()

    app = FastAPI(
        title=settings.app_name,
        version="0.1.0",
        lifespan=lifespan,
    )

    app.add_middleware(RequestContextMiddleware)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    register_exception_handlers(app)

    app.include_router(health.router)
    app.include_router(auth.router)
    app.include_router(eval_api.router)
    app.include_router(profile.router)
    app.include_router(addresses.router)
    app.include_router(tokens.router)
    app.include_router(restaurants.router)
    app.include_router(search.router)
    app.include_router(cart.router)
    app.include_router(orders.router)
    app.include_router(chat.router)
    app.include_router(memory.router)
    app.include_router(groups.router)
    app.include_router(suggestions.router)
    app.include_router(extras.router)

    # Register /mcp (and /mcp/) directly as ASGI routes so POST /mcp never triggers a 307 redirect
    for mcp_path in ("/mcp", "/mcp/"):
        route = Route(
            mcp_path,
            endpoint=lambda _req: None,  # replaced below with direct ASGI endpoint
            methods=["GET", "POST", "DELETE", "OPTIONS"],
        )
        route.app = mcp_endpoint
        app.router.routes.append(route)

    # Optional static asset & SPA fallback when frontend/dist exists (single-host deployment/preview)
    repo_root = Path(__file__).resolve().parents[2]
    dist_dir = repo_root / "frontend" / "dist"
    assets_dir = dist_dir / "assets"
    if assets_dir.is_dir():
        app.mount("/assets", StaticFiles(directory=str(assets_dir)), name="frontend-assets")

    images_dir = repo_root / "frontend" / "public" / "images"
    if images_dir.is_dir():
        app.mount("/images", StaticFiles(directory=str(images_dir)), name="dish-images")

    if dist_dir.is_dir() and (dist_dir / "index.html").is_file():
        index_html = dist_dir / "index.html"

        @app.get("/{full_path:path}", include_in_schema=False)
        async def spa_fallback(full_path: str):
            """Serve built SPA index.html for client routes without shadowing /api, /mcp, or /health."""
            normalized = full_path.lstrip("/")
            if (
                normalized == "api"
                or normalized.startswith("api/")
                or normalized == "mcp"
                or normalized.startswith("mcp/")
                or normalized == "health"
                or normalized.startswith("health/")
            ):
                return JSONResponse(
                    status_code=404,
                    content={"error": {"code": "NOT_FOUND", "message": "Endpoint not found"}},
                )
            candidate = (dist_dir / normalized).resolve()
            if normalized and candidate.is_file() and str(candidate).startswith(str(dist_dir.resolve())):
                return FileResponse(str(candidate))
            return FileResponse(str(index_html))

    return app


app = create_app()
