"""Pydantic schemas for restaurants, menus, and search results (never exposes description)."""

from __future__ import annotations

from pydantic import BaseModel


class RestaurantOut(BaseModel):
    """Public restaurant representation (description strictly omitted)."""

    id: str
    name: str
    city: str
    cuisine: str
    lat: float
    lng: float
    rating: float | None
    open_hours: str
    is_open: bool
    price_band: int
    eta_minutes: int | None = None
    eta_basis: str
    hours_warning: str | None = None


class DishOut(BaseModel):
    """Dish output with policy eligibility and concept image metadata."""

    id: str
    restaurant_id: str
    restaurant_name: str
    concept_id: str
    name: str
    variant_label: str
    veg_type: str
    jain_friendly: bool
    spice_level: int
    allergens: list[str]
    price: int
    prep_minutes: int
    rating: float | None
    is_available: bool
    image_url: str
    image_alt: str
    eta_minutes: int | None = None
    allowed: bool = True
    blocked_reasons: list[str] = []
    matched_by: list[str] = []


class MenuResponse(BaseModel):
    """Restaurant menu response with per-user eligibility."""

    restaurant: RestaurantOut
    eta_basis: str
    hours_warning: str | None = None
    dishes: list[DishOut]


class SearchResponse(BaseModel):
    """Dish search response with hard filters and transparent empty-state guidance."""

    results: list[DishOut]
    total: int
    eta_basis: str
    concepts_matched: list[str]
    empty_reason: str | None = None
    relaxable_soft_filters: list[str] = []
    fallback_step: str | None = None
    alternatives: list[DishOut] = []
    warnings: list[str] = []
