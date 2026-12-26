"""Genie conversational AI endpoints (`POST /api/chat` SSE, `GET/DELETE /api/chat`)."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, Query, Request
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.agent.orchestrator import (
    enforce_chat_quotas,
    get_conversation_state,
    reset_conversation,
    stream_chat_turn,
)
from app.api.deps import AuthContext, get_auth_context
from app.core.config import Settings, get_settings
from app.core.rate_limit import client_ip
from app.db.session import get_db
from app.schemas.chat import ChatSendRequest, ConversationStateOut

router = APIRouter(prefix="/api/chat", tags=["chat"])


@router.get("", response_model=ConversationStateOut)
async def read_chat_history(
    conversation_id: uuid.UUID | None = Query(default=None),
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> ConversationStateOut:
    return await get_conversation_state(db, ctx.user)


@router.delete("")
async def clear_chat_history(
    conversation_id: uuid.UUID | None = Query(default=None),
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> dict:
    return await reset_conversation(db, ctx.user)


@router.post("")
async def send_chat_message(
    payload: ChatSendRequest,
    request: Request,
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> StreamingResponse:
    ip = client_ip(request)
    await enforce_chat_quotas(
        db,
        user=ctx.user,
        ip=ip,
        settings=settings,
        text_len=len(payload.text),
    )
    gen = stream_chat_turn(
        db,
        user=ctx.user,
        profile=ctx.profile,
        settings=settings,
        payload=payload,
        client_ip=ip,
        enforce_quota=False,
    )
    return StreamingResponse(
        gen,
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        },
    )
