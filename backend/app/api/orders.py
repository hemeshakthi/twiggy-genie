"""Order placement, approval, listing, tracking, and cancellation endpoints (`/api/orders*`)."""

from __future__ import annotations

import asyncio
import json
import time
import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Body, Depends, Query, Request, Response
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import AuthContext, get_auth_context
from app.core.config import Settings, get_settings
from app.db.session import get_db
from app.schemas.commerce import CancelOrderRequest, OrderOut, PlaceOrderRequest
from app.services.order_service import (
    approve_order,
    cancel_order,
    get_order,
    list_orders,
    place_order,
)

router = APIRouter(prefix="/api/orders", tags=["orders"])


@router.post("", response_model=OrderOut)
async def create_order(
    payload: PlaceOrderRequest,
    response: Response,
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> OrderOut:
    order_out, created = await place_order(db, ctx.user, ctx.profile, settings, payload)
    response.status_code = 201 if created else 200
    return order_out


@router.post("/{order_id}/approve", response_model=OrderOut)
async def approve_pending_order(
    order_id: uuid.UUID,
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> OrderOut:
    return await approve_order(db, ctx.user, order_id, settings)


@router.get("", response_model=list[OrderOut])
async def read_orders(
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> list[OrderOut]:
    return await list_orders(db, ctx.user)


@router.get("/{order_id}", response_model=OrderOut)
async def read_order_detail(
    order_id: uuid.UUID,
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> OrderOut:
    return await get_order(db, ctx.user, order_id)


def _order_sse(event: str, data: dict) -> str:
    return f"event: {event}\ndata: {json.dumps(data, default=str)}\n\n"


@router.get("/{order_id}/events")
async def stream_order_events(
    order_id: uuid.UUID,
    request: Request,
    once: bool = Query(default=False),
    max_seconds: int = Query(default=25, ge=1, le=120),
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> StreamingResponse:
    """Reconnect-safe SSE stream of persisted simulated order progression + heartbeats."""
    initial = await get_order(db, ctx.user, order_id)

    async def event_stream():
        yield "retry: 2000\n\n"
        current = initial
        emitted_statuses = {ev.status for ev in current.events}
        yield _order_sse("state", {"order": current.model_dump(mode="json")})

        if once or current.status in ("DELIVERED", "CANCELLED"):
            yield _order_sse(
                "done",
                {
                    "order_id": str(current.order_id),
                    "status": current.status,
                    "terminal": current.status in ("DELIVERED", "CANCELLED"),
                },
            )
            return

        started = time.monotonic()
        last_heartbeat = started
        while time.monotonic() - started < max_seconds:
            if await request.is_disconnected():
                return
            await asyncio.sleep(1.0)
            latest = await get_order(db, ctx.user, order_id)
            new_events = [ev for ev in latest.events if ev.status not in emitted_statuses]
            for ev in new_events:
                emitted_statuses.add(ev.status)
                yield _order_sse(
                    "event",
                    {
                        "order_id": str(latest.order_id),
                        "status": ev.status,
                        "occurred_at": ev.occurred_at,
                        "note": ev.note,
                    },
                )
            if new_events or latest.status != current.status or latest.awaiting_app_approval != current.awaiting_app_approval:
                current = latest
                yield _order_sse("state", {"order": current.model_dump(mode="json")})
            if latest.status in ("DELIVERED", "CANCELLED"):
                yield _order_sse(
                    "done",
                    {
                        "order_id": str(latest.order_id),
                        "status": latest.status,
                        "terminal": True,
                    },
                )
                return
            now_mono = time.monotonic()
            if now_mono - last_heartbeat >= 8.0:
                last_heartbeat = now_mono
                yield _order_sse(
                    "heartbeat",
                    {"order_id": str(latest.order_id), "ts": datetime.now(timezone.utc).isoformat()},
                )

        yield _order_sse(
            "done",
            {"order_id": str(current.order_id), "status": current.status, "terminal": False},
        )

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@router.post("/{order_id}/cancel", response_model=OrderOut)
async def cancel_user_order(
    order_id: uuid.UUID,
    payload: CancelOrderRequest = Body(default_factory=CancelOrderRequest),
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> OrderOut:
    return await cancel_order(db, ctx.user, order_id, reason=payload.reason)
