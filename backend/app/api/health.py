"""Liveness and Neon readiness health endpoints."""

from __future__ import annotations

from fastapi import APIRouter

from app.core.errors import AppError
from app.db.session import check_database_health

router = APIRouter(prefix="/health", tags=["health"])


@router.get("/live")
async def health_live() -> dict[str, str]:
    """Process liveness check."""
    return {"status": "alive"}


@router.get("/ready")
async def health_ready() -> dict[str, str]:
    """Database connectivity readiness check (runs SELECT 1, zero secrets exposed)."""
    try:
        status = await check_database_health()
    except Exception as exc:
        raise AppError(503, "DB_UNAVAILABLE", "Database readiness check failed.") from exc
    if not status.get("ok"):
        raise AppError(503, "DB_UNAVAILABLE", "Database SELECT 1 failed.")
    return {"status": "ready", "db": "ok"}
