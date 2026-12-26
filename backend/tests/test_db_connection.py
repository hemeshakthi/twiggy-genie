"""Live Neon PostgreSQL connectivity and Alembic configuration tests."""

from __future__ import annotations

import asyncio
import sys
from pathlib import Path

from alembic.config import Config
from alembic.runtime.migration import MigrationContext
from alembic.script import ScriptDirectory
from sqlalchemy import create_engine, pool, text

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.core.config import get_settings, resolve_connect_args
from app.db.session import check_database_health, get_async_engine, get_sync_engine


def test_sync_sqlalchemy_select_1() -> None:
    get_settings.cache_clear()
    get_sync_engine.cache_clear()
    engine = get_sync_engine()
    with engine.connect() as conn:
        result = conn.execute(text("SELECT 1")).scalar_one()
    assert result == 1


def test_async_sqlalchemy_select_1() -> None:
    if sys.platform == "win32":
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

    get_settings.cache_clear()
    get_async_engine.cache_clear()

    async def run() -> dict:
        try:
            return await check_database_health()
        finally:
            await get_async_engine().dispose()

    status = asyncio.run(run())
    assert status["ok"] is True
    assert status["select_1"] == 1
    assert bool(status["database"])
    assert "PostgreSQL" in status["version"]


def test_alembic_unpooled_connection() -> None:
    backend_dir = Path(__file__).resolve().parents[1]
    alembic_cfg = Config(str(backend_dir / "alembic.ini"))
    assert alembic_cfg.get_main_option("script_location") == "migrations"
    alembic_cfg.set_main_option("script_location", str(backend_dir / "migrations"))

    expected_heads = tuple(ScriptDirectory.from_config(alembic_cfg).get_heads())
    unpooled_url = get_settings().sqlalchemy_database_url(unpooled=True)
    engine = create_engine(
        unpooled_url,
        poolclass=pool.NullPool,
        connect_args=resolve_connect_args(unpooled_url),
    )
    try:
        with engine.connect() as conn:
            assert conn.execute(text("SELECT 1")).scalar_one() == 1
            ctx = MigrationContext.configure(conn)
            assert ctx.get_current_heads() == expected_heads
    finally:
        engine.dispose()
