"""Authenticated user profile endpoints (`GET/PATCH /api/me`)."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import AuthContext, get_auth_context
from app.db.session import get_db
from app.schemas.auth import ProfileOut, ProfileUpdateRequest
from app.services.auth_service import build_profile_out, update_user_profile

router = APIRouter(prefix="/api", tags=["profile"])


@router.get("/me", response_model=ProfileOut)
async def read_me(ctx: AuthContext = Depends(get_auth_context)) -> ProfileOut:
    return build_profile_out(ctx.user, ctx.profile)


@router.patch("/me", response_model=ProfileOut)
async def patch_me(
    payload: ProfileUpdateRequest,
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> ProfileOut:
    return await update_user_profile(db, ctx.user, ctx.profile, payload)
