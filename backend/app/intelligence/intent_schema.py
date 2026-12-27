"""Strict Pydantic QueryIntent schema with closed 46-concept vocabulary."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.auth import AllergenType, DietType

ConceptId = Literal[
    "aloo-paratha",
    "bhel-puri",
    "butter-chicken",
    "chettinad-chicken",
    "chicken-kathi-roll",
    "chilli-paneer",
    "chocolate-brownie",
    "chole-bhature",
    "crab-masala",
    "dabeli",
    "dal-makhani",
    "egg-biryani",
    "egg-fried-rice",
    "fish-fry",
    "fruit-custard",
    "grilled-chicken-bowl",
    "gulab-jamun",
    "hyderabadi-chicken-biryani",
    "idli-sambar",
    "jeera-rice",
    "kadai-paneer",
    "kung-pao-chicken",
    "lemon-rice",
    "masala-dosa",
    "medu-vada",
    "millet-khichdi",
    "mutton-biryani",
    "mysore-masala-dosa",
    "paneer-biryani",
    "paneer-butter-masala",
    "paneer-tikka-salad",
    "pani-puri",
    "pav-bhaji",
    "peanut-chikki",
    "prawn-curry",
    "quinoa-salad",
    "rasmalai",
    "rava-upma",
    "rogan-josh",
    "schezwan-fried-rice",
    "sprouts-chaat",
    "vada-pav",
    "veg-dum-biryani",
    "veg-hakka-noodles",
    "veg-manchurian",
    "veg-thali-coastal",
]

ActionType = Literal[
    "search",
    "menu",
    "add",
    "set_quantity",
    "swap",
    "remove",
    "view_cart",
    "preview",
    "place",
    "track",
    "cancel",
    "usual",
    "clarify",
]

PriceScope = Literal["item", "order", "per_person", "ambiguous"]


class PersonConstraint(BaseModel):
    """Per-person restrictions extracted for multi-person requests."""

    model_config = ConfigDict(extra="forbid")

    label: str = Field(min_length=1, max_length=64)
    diet: DietType | None = None
    exclude_allergens: list[AllergenType] = Field(default_factory=list)


class QueryIntent(BaseModel):
    """Closed-vocabulary structured representation of a user request."""

    model_config = ConfigDict(extra="forbid")

    actions: list[ActionType] = Field(default_factory=lambda: ["search"])
    concept_ids: list[ConceptId] = Field(default_factory=list)
    exclude_concept_ids: list[ConceptId] = Field(default_factory=list)
    restaurant_query: str | None = None
    city: str | None = None
    cuisine: str | None = None
    meal_period: Literal["breakfast", "lunch", "snacks", "dinner"] | None = None
    quantity: int | None = Field(default=None, ge=1, le=50)
    party_size: int | None = Field(default=None, ge=1, le=20)
    people: list[PersonConstraint] = Field(default_factory=list)
    diet: DietType | None = None
    exclude_allergens: list[AllergenType] = Field(default_factory=list)
    max_price: int | None = Field(default=None, gt=0)
    price_scope: PriceScope | None = None
    max_eta: int | None = Field(default=None, gt=0, le=180)
    min_spice: int | None = Field(default=None, ge=0, le=5)
    max_spice: int | None = Field(default=None, ge=0, le=5)
    location_ref: str | None = None
    soft_preferences: list[str] = Field(default_factory=list)
    refers_to: str | None = None
    swap_from: str | None = None
    swap_to: str | None = None
    ambiguities: list[str] = Field(default_factory=list)
    confidence: float = Field(default=1.0, ge=0.0, le=1.0)
