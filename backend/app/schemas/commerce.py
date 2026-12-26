"""Pydantic request and response schemas for cart, preview, orders, and tracking."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field, StrictInt, field_validator

from app.schemas.auth import AllergenType, DietType

OrderStatusType = Literal[
    "PLACED",
    "ACCEPTED",
    "PREPARING",
    "OUT_FOR_DELIVERY",
    "DELIVERED",
    "CANCELLED",
]


class CartItemRequest(BaseModel):
    """Add, increment, set quantity, remove (set 0), or replace restaurant in cart."""

    dish_id: str = Field(min_length=1, max_length=32)
    quantity: StrictInt
    mode: Literal["add", "set"] = "add"
    replace: bool = False
    order_exclude_allergens: list[AllergenType] | None = None
    order_diet_override: DietType | None = None

    @field_validator("quantity")
    @classmethod
    def check_qty_bounds(cls, v: int) -> int:
        if v < 0 or v > 50:
            raise ValueError("quantity must be between 0 and 50")
        return v


class CartRestaurantOut(BaseModel):
    """Restaurant summary embedded inside Cart and OrderPreview."""

    id: str
    name: str
    city: str
    cuisine: str
    is_open: bool
    open_hours: str
    hours_warning: str | None = None
    eta_minutes: int
    eta_basis: str


class CartItemOut(BaseModel):
    """Revalidated line item in the active cart."""

    dish_id: str
    name: str
    variant_label: str
    concept_id: str
    unit_price: int
    quantity: int
    line_total: int
    veg_type: str
    jain_friendly: bool
    allergens: list[str]
    is_available: bool
    image_url: str
    image_alt: str
    eligible: bool
    blocked_reasons: list[str] = Field(default_factory=list)


class CartOut(BaseModel):
    """Authoritative server-side cart representation."""

    cart_id: uuid.UUID
    restaurant: CartRestaurantOut | None = None
    version: int
    items: list[CartItemOut] = Field(default_factory=list)
    subtotal: int
    total: int
    item_count: int
    budget: int
    over_budget: bool
    order_exclude_allergens: list[str] = Field(default_factory=list)
    order_diet_override: str | None = None
    warnings: list[str] = Field(default_factory=list)


class OrderPreviewRequest(BaseModel):
    """Request to validate cart and mint a bound confirmation token."""

    max_total: StrictInt | None = Field(default=None, gt=0, le=1_000_000)
    order_exclude_allergens: list[AllergenType] | None = None


class OrderPreviewResponse(BaseModel):
    """Bound preview snapshot returned before final order placement."""

    valid: bool = True
    confirmation_id: str
    expires_at: datetime
    cart_version: int
    snapshot_hash: str
    restaurant: CartRestaurantOut
    items: list[CartItemOut]
    subtotal: int
    total: int
    eta_minutes: int
    eta_basis: str
    address_summary: dict
    diet_allergen_summary: dict
    cross_contact_warning: str
    requires_ack: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)


class PlaceOrderRequest(BaseModel):
    """Atomic confirmation-consume order placement payload."""

    confirmation_id: str = Field(min_length=8, max_length=128)
    acknowledge: list[str] = Field(default_factory=list)
    idempotency_key: str | None = Field(default=None, min_length=1, max_length=128)


class OrderItemOut(BaseModel):
    """Immutable placed order line item."""

    dish_id: str
    dish_name: str
    concept_id: str
    unit_price: int
    quantity: int
    line_total: int
    veg_type: str
    allergens: list[str]
    participant_name: str | None = None


class OrderEventOut(BaseModel):
    """Persisted order status event."""

    status: OrderStatusType
    occurred_at: datetime
    note: str


class OrderOut(BaseModel):
    """Full order record including persisted simulated lifecycle events."""

    order_id: uuid.UUID
    order_number: str
    status: OrderStatusType
    awaiting_app_approval: bool
    restaurant_id: str
    restaurant_name: str
    subtotal: int
    total: int
    eta_minutes: int
    eta_basis: str
    address_snapshot: dict
    items: list[OrderItemOut]
    events: list[OrderEventOut]
    placed_at: datetime
    cancelled_at: datetime | None = None
    cancel_reason: str | None = None
    simulated: bool = True


class CancelOrderRequest(BaseModel):
    """Optional cancellation reason."""

    reason: str | None = Field(default=None, max_length=300)
