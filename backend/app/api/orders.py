"""Order placement, approval, listing, tracking, and cancellation endpoints (`/api/orders*`)."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Body, Depends, Response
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


@router.post("/{order_id}/cancel", response_model=OrderOut)
async def cancel_user_order(
    order_id: uuid.UUID,
    payload: CancelOrderRequest = Body(default_factory=CancelOrderRequest),
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> OrderOut:
    return await cancel_order(db, ctx.user, order_id, reason=payload.reason)
