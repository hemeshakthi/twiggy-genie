"""ORM models for Phase 12 Extras: UserFavourite, RecentSearch, SavedMeal, DismissedNotice."""

from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class UserFavourite(Base):
    """Per-user bookmarked dish or restaurant (`EX1`)."""

    __tablename__ = "user_favourites"
    __table_args__ = (
        CheckConstraint("target_type IN ('dish', 'restaurant')", name="ck_user_fav_type"),
        UniqueConstraint("user_id", "target_type", "target_id", name="uq_user_fav_target"),
        Index("ix_user_favourites_user_id", "user_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )
    target_type: Mapped[str] = mapped_column(Text, nullable=False)
    target_id: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )


class RecentSearch(Base):
    """Per-user recent search history (`EX1`)."""

    __tablename__ = "recent_searches"
    __table_args__ = (
        UniqueConstraint("user_id", "normalized_query", name="uq_recent_search_user_norm"),
        Index("ix_recent_searches_user_time", "user_id", "searched_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )
    query_text: Mapped[str] = mapped_column(Text, nullable=False)
    normalized_query: Mapped[str] = mapped_column(Text, nullable=False)
    city: Mapped[str | None] = mapped_column(Text, nullable=True)
    searched_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )


class SavedMeal(Base):
    """Per-user saved meal combination tied to actual DB dish IDs and quantities (`EX2`)."""

    __tablename__ = "saved_meals"
    __table_args__ = (
        UniqueConstraint("user_id", "name", name="uq_saved_meals_user_name"),
        Index("ix_saved_meals_user_id", "user_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )
    name: Mapped[str] = mapped_column(Text, nullable=False)
    restaurant_id: Mapped[str] = mapped_column(
        Text,
        ForeignKey("restaurants.id"),
        nullable=False,
    )
    items_json: Mapped[list[dict]] = mapped_column(JSONB, nullable=False, default=list)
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


class DismissedNotice(Base):
    """Persisted dismissal records for derived in-app order/group activity notices (`EX5`)."""

    __tablename__ = "dismissed_notices"
    __table_args__ = (
        UniqueConstraint("user_id", "notice_key", name="uq_dismissed_notice_user_key"),
        Index("ix_dismissed_notices_user_id", "user_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )
    notice_key: Mapped[str] = mapped_column(Text, nullable=False)
    dismissed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )
