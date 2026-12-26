"""Derived user preference memory endpoints (`GET/DELETE /api/memory`, `POST /api/memory/{id}/load`)."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Body, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import AuthContext, get_auth_context
from app.core.config import Settings, get_settings
from app.db.session import get_db
from app.schemas.memory import LoadMemoryRequest, LoadMemoryResponse, MemoryListOut
from app.services.memory_service import (
    clear_all_memories,
    delete_memory_item,
    list_memories,
    load_memory_into_cart,
)

router = APIRouter(prefix="/api/memory", tags=["memory"])


@router.get("", response_model=MemoryListOut)
async def read_memories(
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> MemoryListOut:
    return await list_memories(db, ctx.user, ctx.profile, settings)


@router.delete("/{memory_id}")
async def remove_memory(
    memory_id: uuid.UUID,
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> dict[str, bool]:
    return await delete_memory_item(db, ctx.user, memory_id)


@router.delete("")
async def wipe_all_memories(
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> dict[str, bool]:
    return await clear_all_memories(db, ctx.user, ctx.profile)


@router.post("/{memory_id}/load", response_model=LoadMemoryResponse)
async def load_memory_to_cart(
    memory_id: uuid.UUID,
    payload: LoadMemoryRequest = Body(default_factory=LoadMemoryRequest),
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> LoadMemoryResponse:
    return await load_memory_into_cart(
        db,
        ctx.user,
        ctx.profile,
        settings,
        memory_id,
        replace=payload.replace,
    )
