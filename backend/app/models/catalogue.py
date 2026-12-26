"""ORM models for food ontology, restaurants, and dishes."""

from __future__ import annotations

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Double,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    Text,
)
from sqlalchemy.dialects.postgresql import ARRAY, JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class FoodOntology(Base):
    """Versioned concept taxonomy for the 46 base dataset dishes."""

    __tablename__ = "food_ontology"

    concept_id: Mapped[str] = mapped_column(Text, primary_key=True)
    canonical_name: Mapped[str] = mapped_column(Text, unique=True, nullable=False)
    aliases: Mapped[list[str]] = mapped_column(ARRAY(Text), nullable=False, default=list)
    language_aliases: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)
    curator_category: Mapped[str | None] = mapped_column(Text, nullable=True)
    meal_periods: Mapped[list[str]] = mapped_column(ARRAY(Text), nullable=False, default=list)
    curator_tags: Mapped[list[str]] = mapped_column(ARRAY(Text), nullable=False, default=list)
    provenance: Mapped[str] = mapped_column(Text, nullable=False, default="curator")
    ontology_version: Mapped[str] = mapped_column(Text, nullable=False, default="v1")
    image_slug: Mapped[str] = mapped_column(Text, nullable=False)

    dishes: Mapped[list[Dish]] = relationship(back_populates="concept")


class Restaurant(Base):
    """Restaurant catalogue row preserving original R001..R120 IDs."""

    __tablename__ = "restaurants"
    __table_args__ = (
        CheckConstraint("price_band BETWEEN 1 AND 4", name="ck_restaurants_price_band"),
        Index("ix_restaurants_city_open", "city", "is_open"),
        Index("ix_restaurants_cuisine", "cuisine"),
    )

    id: Mapped[str] = mapped_column(Text, primary_key=True)
    name: Mapped[str] = mapped_column(Text, nullable=False)
    city: Mapped[str] = mapped_column(Text, nullable=False)
    cuisine: Mapped[str] = mapped_column(Text, nullable=False)
    # Quarantined at import: contains 8 prompt-injection traps and is never exposed in outputs.
    description_quarantined: Mapped[str] = mapped_column(Text, nullable=False, default="")
    lat: Mapped[float] = mapped_column(Double, nullable=False)
    lng: Mapped[float] = mapped_column(Double, nullable=False)
    rating: Mapped[float | None] = mapped_column(Numeric(3, 2), nullable=True)
    open_hours: Mapped[str] = mapped_column(Text, nullable=False)
    is_open: Mapped[bool] = mapped_column(Boolean, nullable=False)
    price_band: Mapped[int] = mapped_column(Integer, nullable=False)

    dishes: Mapped[list[Dish]] = relationship(
        back_populates="restaurant",
        cascade="all, delete-orphan",
    )


class Dish(Base):
    """Dish catalogue row preserving original D0001..D3000 IDs."""

    __tablename__ = "dishes"
    __table_args__ = (
        CheckConstraint("veg_type IN ('veg', 'egg', 'nonveg')", name="ck_dishes_veg_type"),
        CheckConstraint("spice_level BETWEEN 0 AND 5", name="ck_dishes_spice_level"),
        CheckConstraint("price > 0", name="ck_dishes_price_positive"),
        CheckConstraint("prep_minutes > 0", name="ck_dishes_prep_positive"),
        Index("ix_dishes_restaurant_id", "restaurant_id"),
        Index("ix_dishes_concept_id", "concept_id"),
        Index("ix_dishes_veg_price", "veg_type", "jain_friendly", "price"),
    )

    id: Mapped[str] = mapped_column(Text, primary_key=True)
    restaurant_id: Mapped[str] = mapped_column(
        Text,
        ForeignKey("restaurants.id", ondelete="CASCADE"),
        nullable=False,
    )
    concept_id: Mapped[str] = mapped_column(
        Text,
        ForeignKey("food_ontology.concept_id"),
        nullable=False,
    )
    name: Mapped[str] = mapped_column(Text, nullable=False)
    variant_label: Mapped[str] = mapped_column(Text, nullable=False, default="Plain")
    veg_type: Mapped[str] = mapped_column(Text, nullable=False)
    jain_friendly: Mapped[bool] = mapped_column(Boolean, nullable=False)
    spice_level: Mapped[int] = mapped_column(Integer, nullable=False)
    allergens: Mapped[list[str]] = mapped_column(ARRAY(Text), nullable=False, default=list)
    price: Mapped[int] = mapped_column(Integer, nullable=False)
    prep_minutes: Mapped[int] = mapped_column(Integer, nullable=False)
    rating: Mapped[float | None] = mapped_column(Numeric(3, 2), nullable=True)
    is_available: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)

    restaurant: Mapped[Restaurant] = relationship(back_populates="dishes")
    concept: Mapped[FoodOntology] = relationship(back_populates="dishes")
