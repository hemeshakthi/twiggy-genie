"""Pydantic schemas for G2 derived user preference memories (`/api/memory`)."""

from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, Field

from app.schemas.commerce import CartOut


class MemoryDishStatusOut(BaseModel):
    """Single dish line inside a learned usual memory with live policy/price revalidation."""

    dish_id: str
    dish_name: str
    concept_id: str
    quantity: int
    recorded_unit_price: int
    current_unit_price: int | None
    price_changed: bool
    eligible: bool
    blocked_reasons: list[str]
    image_url: str
    image_alt: str


class MemoryItemOut(BaseModel):
    """Derived preference memory derived solely from >=3 real non-cancelled orders."""

    id: uuid.UUID
    kind: str
    memory_key: str
    summary: str
    restaurant_id: str
    restaurant_name: str
    restaurant_is_open: bool
    sample_count: int
    source_order_ids: list[str]
    source_order_numbers: list[str]
    items: list[MemoryDishStatusOut]
    eligible_all: bool
    blocked_summary: str | None = None
    price_changed: bool
    total_current_price: int
    updated_at: datetime


class MemoryListOut(BaseModel):
    """Response for GET /api/memory."""

    memories: list[MemoryItemOut]
    total_completed_orders: int
    min_orders_required: int = 3


class LoadMemoryRequest(BaseModel):
    """Request for POST /api/memory/{id}/load."""

    replace: bool = False


class LoadMemoryResponse(BaseModel):
    """Result after revalidating and loading eligible memory dishes into cart."""

    cart: CartOut
    skipped_items: list[dict] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
