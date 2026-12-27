"""Pydantic schemas for Phase 12 Extras: favourites, recent searches, saved meals, notices."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field, field_validator

from app.schemas.catalogue import DishOut, RestaurantOut
from app.schemas.commerce import CartOut


class FavouriteToggleRequest(BaseModel):
    target_type: Literal["dish", "restaurant"]
    target_id: str = Field(min_length=1, max_length=32)


class FavouriteDishOut(BaseModel):
    favourite_id: uuid.UUID
    created_at: datetime
    dish: DishOut


class FavouriteRestaurantOut(BaseModel):
    favourite_id: uuid.UUID
    created_at: datetime
    restaurant: RestaurantOut


class FavouritesListOut(BaseModel):
    dishes: list[FavouriteDishOut]
    restaurants: list[FavouriteRestaurantOut]


class RecentSearchOut(BaseModel):
    id: uuid.UUID
    query_text: str
    city: str | None = None
    searched_at: datetime


class RecordSearchRequest(BaseModel):
    query_text: str = Field(min_length=1, max_length=120)
    city: str | None = Field(default=None, max_length=64)


class SavedMealItemIn(BaseModel):
    dish_id: str = Field(min_length=1, max_length=32)
    quantity: int = Field(ge=1, le=50)


class CreateSavedMealRequest(BaseModel):
    name: str = Field(min_length=2, max_length=60)
    from_cart: bool = False
    items: list[SavedMealItemIn] = Field(default_factory=list)

    @field_validator("name")
    @classmethod
    def _clean_name(cls, v: str) -> str:
        cleaned = " ".join(v.strip().split())
        if len(cleaned) < 2:
            raise ValueError("Meal name must be at least 2 characters")
        return cleaned


class SavedMealDishStatusOut(BaseModel):
    dish_id: str
    dish_name: str
    quantity: int
    current_unit_price: int | None
    eligible: bool
    blocked_reasons: list[str]
    image_url: str
    image_alt: str


class SavedMealOut(BaseModel):
    id: uuid.UUID
    name: str
    restaurant_id: str
    restaurant_name: str
    restaurant_is_open: bool
    items: list[SavedMealDishStatusOut]
    eligible_all: bool
    blocked_summary: str | None = None
    total_current_price: int
    updated_at: datetime


class LoadSavedMealRequest(BaseModel):
    replace: bool = False


class LoadSavedMealResponse(BaseModel):
    cart: CartOut
    skipped_items: list[dict[str, Any]]
    warnings: list[str]


class NoticeOut(BaseModel):
    notice_key: str
    kind: Literal["order", "group"]
    title: str
    body: str
    link_path: str
    occurred_at: datetime
    dismissed: bool = False


class NoticesListOut(BaseModel):
    notices: list[NoticeOut]
    unread_count: int
