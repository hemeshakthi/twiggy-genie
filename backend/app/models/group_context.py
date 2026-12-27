"""ORM models for Group Ordering (groups, group_participants, group_items) & WeatherCache."""

from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    Double,
    ForeignKey,
    Index,
    Integer,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import ARRAY, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class Group(Base):
    """Owner-led group order session accessible via expiring invite token."""

    __tablename__ = "groups"
    __table_args__ = (
        CheckConstraint(
            "status IN ('OPEN', 'PREVIEWED', 'PLACED', 'EXPIRED', 'CANCELLED')",
            name="ck_groups_status",
        ),
        Index("ix_groups_owner_user_id", "owner_user_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    title: Mapped[str] = mapped_column(Text, nullable=False)
    owner_user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )
    invite_token_hash: Mapped[str] = mapped_column(Text, nullable=False, unique=True)
    restaurant_id: Mapped[str | None] = mapped_column(
        Text,
        ForeignKey("restaurants.id"),
        nullable=True,
    )
    status: Mapped[str] = mapped_column(Text, nullable=False, default="OPEN")
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    max_participants: Mapped[int] = mapped_column(Integer, nullable=False, default=12)
    per_person_budget: Mapped[int | None] = mapped_column(Integer, nullable=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    active_confirmation_id: Mapped[str | None] = mapped_column(Text, nullable=True)
    placed_order_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )

    participants: Mapped[list[GroupParticipant]] = relationship(
        back_populates="group",
        cascade="all, delete-orphan",
    )
    items: Mapped[list[GroupItem]] = relationship(
        back_populates="group",
        cascade="all, delete-orphan",
    )


class GroupParticipant(Base):
    """Owner or joined guest participant inside a group session with per-person restrictions."""

    __tablename__ = "group_participants"
    __table_args__ = (
        CheckConstraint("diet IN ('veg', 'jain', 'eggetarian', 'nonveg')", name="ck_gp_diet"),
        CheckConstraint("role IN ('owner', 'guest')", name="ck_gp_role"),
        CheckConstraint("status IN ('ACTIVE', 'REMOVED')", name="ck_gp_status"),
        Index("ix_group_participants_group_id", "group_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    group_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("groups.id", ondelete="CASCADE"),
        nullable=False,
    )
    user_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    token_hash: Mapped[str | None] = mapped_column(Text, nullable=True, unique=True)
    display_name: Mapped[str] = mapped_column(Text, nullable=False)
    diet: Mapped[str] = mapped_column(Text, nullable=False)
    allergens: Mapped[list[str]] = mapped_column(ARRAY(Text), nullable=False, default=list)
    role: Mapped[str] = mapped_column(Text, nullable=False, default="guest")
    status: Mapped[str] = mapped_column(Text, nullable=False, default="ACTIVE")
    joined_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )
    removed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    group: Mapped[Group] = relationship(back_populates="participants")
    items: Mapped[list[GroupItem]] = relationship(
        back_populates="participant",
        cascade="all, delete-orphan",
    )


class GroupItem(Base):
    """Participant-owned dish selection inside a group order."""

    __tablename__ = "group_items"
    __table_args__ = (
        CheckConstraint("quantity >= 1 AND quantity <= 50", name="ck_group_items_qty"),
        UniqueConstraint("group_id", "participant_id", "dish_id", name="uq_group_item_part_dish"),
        Index("ix_group_items_group_id", "group_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    group_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("groups.id", ondelete="CASCADE"),
        nullable=False,
    )
    participant_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("group_participants.id", ondelete="CASCADE"),
        nullable=False,
    )
    dish_id: Mapped[str] = mapped_column(
        Text,
        ForeignKey("dishes.id"),
        nullable=False,
    )
    quantity: Mapped[int] = mapped_column(Integer, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )

    group: Mapped[Group] = relationship(back_populates="items")
    participant: Mapped[GroupParticipant] = relationship(back_populates="items")


class WeatherCache(Base):
    """Cached real weather snapshot per city for context suggestions with explicit attribution."""

    __tablename__ = "weather_cache"

    city: Mapped[str] = mapped_column(Text, primary_key=True)
    provider: Mapped[str] = mapped_column(Text, nullable=False)
    condition: Mapped[str] = mapped_column(Text, nullable=False)
    temp_c: Mapped[float] = mapped_column(Double, nullable=False)
    is_raining: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    weather_code: Mapped[int | None] = mapped_column(Integer, nullable=True)
    fetched_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
