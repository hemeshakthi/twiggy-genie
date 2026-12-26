"""Cart management and bound order-preview endpoints (`GET/POST /api/cart*`)."""

from __future__ import annotations

from fastapi import APIRouter, Body, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import AuthContext, get_auth_context
from app.core.config import Settings, get_settings
from app.db.session import get_db
from app.schemas.commerce import (
    CartItemRequest,
    CartOut,
    OrderPreviewRequest,
    OrderPreviewResponse,
)
from app.services.cart_service import update_cart_item, view_cart
from app.services.confirmation_service import preview_order

router = APIRouter(prefix="/api/cart", tags=["cart"])


@router.get("", response_model=CartOut)
async def get_cart(
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> CartOut:
    return await view_cart(db, ctx.user, ctx.profile, settings)


@router.post("/items", response_model=CartOut)
async def upsert_cart_item(
    payload: CartItemRequest,
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> CartOut:
    return await update_cart_item(db, ctx.user, ctx.profile, settings, payload)


@router.post("/preview", response_model=OrderPreviewResponse)
async def create_order_preview(
    payload: OrderPreviewRequest = Body(default_factory=OrderPreviewRequest),
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> OrderPreviewResponse:
    return await preview_order(db, ctx.user, ctx.profile, settings, payload)
