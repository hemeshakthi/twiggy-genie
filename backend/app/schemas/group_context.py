"""Pydantic schemas for Group Ordering (`/api/groups/*`) and Context Suggestions (`/api/suggestions`)."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field, field_validator

from app.schemas.auth import AllergenType, DietType
from app.schemas.commerce import CartRestaurantOut, OrderPreviewResponse
from app.schemas.catalogue import DishOut


class CreateGroupRequest(BaseModel):
    title: str = Field(min_length=2, max_length=80)
    restaurant_id: str | None = Field(default=None, max_length=32)
    expires_in_minutes: int = Field(default=120, ge=15, le=480)
    per_person_budget: int | None = Field(default=None, gt=0, le=50000)


class JoinGroupRequest(BaseModel):
    display_name: str = Field(min_length=1, max_length=48)
    diet: DietType
    allergens: list[AllergenType] = Field(default_factory=list)

    @field_validator("display_name")
    @classmethod
    def _clean_name(cls, v: str) -> str:
        clean = " ".join(v.strip().split())
        if not clean:
            raise ValueError("Display name cannot be blank")
        return clean


class GroupItemMutationRequest(BaseModel):
    dish_id: str = Field(min_length=1, max_length=32)
    quantity: int = Field(ge=0, le=50)
    mode: Literal["add", "set"] = "add"


class GroupPlaceOrderRequest(BaseModel):
    confirmation_id: str = Field(min_length=8, max_length=128)
    acknowledge: list[str] = Field(default_factory=list)
    idempotency_key: str = Field(min_length=4, max_length=128)


class GroupParticipantOut(BaseModel):
    id: uuid.UUID
    display_name: str
    diet: DietType
    allergens: list[AllergenType]
    role: Literal["owner", "guest"]
    status: Literal["ACTIVE", "REMOVED"]
    subtotal: int
    budget_status: str | None = None
    joined_at: datetime


class GroupItemOut(BaseModel):
    id: uuid.UUID
    participant_id: uuid.UUID
    participant_name: str
    dish_id: str
    dish_name: str
    concept_id: str
    unit_price: int
    quantity: int
    line_total: int
    veg_type: str
    jain_friendly: bool
    allergens: list[str]
    image_url: str
    image_alt: str
    eligible: bool
    blocked_reasons: list[str]


class GroupStateOut(BaseModel):
    id: uuid.UUID
    title: str
    status: str
    version: int
    restaurant: CartRestaurantOut | None
    expires_at: datetime
    per_person_budget: int | None
    budget_split_note: str
    subtotal: int
    total: int
    active_confirmation_id: str | None
    placed_order_id: uuid.UUID | None
    my_participant_id: uuid.UUID
    my_role: Literal["owner", "guest"]
    participants: list[GroupParticipantOut]
    items: list[GroupItemOut]
    warnings: list[str] = Field(default_factory=list)


class CreateGroupResponse(BaseModel):
    group: GroupStateOut
    invite_token: str
    invite_path: str


class JoinGroupResponse(BaseModel):
    group: GroupStateOut
    participant_token: str


class GroupListItemOut(BaseModel):
    id: uuid.UUID
    title: str
    status: str
    restaurant_name: str | None
    participant_count: int
    total: int
    expires_at: datetime
    my_role: Literal["owner", "guest"]


class WeatherSnapshotOut(BaseModel):
    city: str
    provider: str
    attribution_url: str
    condition: str
    temp_c: float
    is_raining: bool
    weather_code: int | None
    fetched_at: datetime


class SuggestionDishOut(BaseModel):
    dish: DishOut
    why_suggested: str


class SuggestionsResponse(BaseModel):
    meal_period: Literal["breakfast", "lunch", "snacks", "dinner"]
    meal_period_label: str
    ist_time: str
    city: str
    weather_opted_out: bool
    weather: WeatherSnapshotOut | None
    weather_unavailable_reason: str | None
    suggestions: list[SuggestionDishOut]
    disclaimer: str


class SuggestionsOptOutRequest(BaseModel):
    opt_out: bool
