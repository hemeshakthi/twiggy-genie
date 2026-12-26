"""Personal MCP bearer token management (`GET/POST/DELETE /api/tokens`)."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import AuthContext, get_auth_context
from app.db.session import get_db
from app.schemas.auth import TokenCreateRequest, TokenCreatedResponse, TokenListItem
from app.services.auth_service import (
    create_personal_token,
    list_personal_tokens,
    revoke_personal_token,
)

router = APIRouter(prefix="/api/tokens", tags=["tokens"])


@router.get("", response_model=list[TokenListItem])
async def get_tokens(
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> list[TokenListItem]:
    return await list_personal_tokens(db, ctx.user.id)


@router.post("", status_code=201, response_model=TokenCreatedResponse)
async def mint_token(
    payload: TokenCreateRequest,
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> TokenCreatedResponse:
    return await create_personal_token(db, ctx.user.id, payload)


@router.delete("/{token_id}")
async def revoke_token(
    token_id: uuid.UUID,
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> dict[str, bool]:
    await revoke_personal_token(db, ctx.user.id, token_id)
    return {"ok": True}
