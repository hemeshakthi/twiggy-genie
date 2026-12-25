"""SQLAlchemy sync and async engines configured for Neon PostgreSQL."""

from __future__ import annotations

from collections.abc import AsyncIterator
from functools import lru_cache
from typing import Any

from sqlalchemy import Engine, create_engine, text
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.pool import NullPool

from app.core.config import Settings, get_settings, resolve_connect_args


def _pool_kwargs(settings: Settings, db_url: str) -> dict[str, Any]:
    kwargs: dict[str, Any] = {}
    connect_args = resolve_connect_args(db_url)
    if connect_args:
        kwargs["connect_args"] = connect_args
    if settings.db_use_null_pool:
        kwargs["poolclass"] = NullPool
    else:
        kwargs.update(
            {
                "pool_size": settings.db_pool_size,
                "max_overflow": settings.db_max_overflow,
                "pool_recycle": settings.db_pool_recycle_seconds,
                "pool_pre_ping": True,
            }
        )
    return kwargs


@lru_cache(maxsize=1)
def get_sync_engine() -> Engine:
    """Return cached synchronous SQLAlchemy Engine for Neon."""
    settings = get_settings()
    db_url = settings.sqlalchemy_database_url(unpooled=False)
    return create_engine(db_url, **_pool_kwargs(settings, db_url))


@lru_cache(maxsize=1)
def get_async_engine() -> AsyncEngine:
    """Return cached asynchronous SQLAlchemy Engine for Neon (psycopg3)."""
    settings = get_settings()
    db_url = settings.sqlalchemy_database_url(unpooled=False)
    return create_async_engine(db_url, **_pool_kwargs(settings, db_url))


@lru_cache(maxsize=1)
def get_async_sessionmaker() -> async_sessionmaker[AsyncSession]:
    """Return cached async session factory."""
    return async_sessionmaker(
        bind=get_async_engine(),
        expire_on_commit=False,
        autoflush=False,
    )


async def get_db() -> AsyncIterator[AsyncSession]:
    """FastAPI dependency yielding an async database session."""
    session_factory = get_async_sessionmaker()
    async with session_factory() as session:
        yield session


async def check_database_health() -> dict[str, Any]:
    """Execute `SELECT 1` and return non-secret Neon database status."""
    engine = get_async_engine()
    async with engine.connect() as conn:
        one = (await conn.execute(text("SELECT 1"))).scalar_one()
        meta = (
            await conn.execute(
                text("SELECT current_database() AS db_name, current_user AS db_user, version() AS pg_version")
            )
        ).mappings().one()
    return {
        "ok": one == 1,
        "select_1": one,
        "database": meta["db_name"],
        "user": meta["db_user"],
        "version": meta["pg_version"],
    }
