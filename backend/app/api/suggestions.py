"""Time & weather context-aware dish suggestion endpoints (`/api/suggestions*`)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import AuthContext, get_auth_context
from app.core.config import Settings, get_settings
from app.db.session import get_db
from app.schemas.group_context import SuggestionsOptOutRequest, SuggestionsResponse
from app.services.context_service import get_context_suggestions, set_suggestions_opt_out

router = APIRouter(prefix="/api/suggestions", tags=["suggestions"])


@router.get("", response_model=SuggestionsResponse)
async def read_context_suggestions(
    opt_out: bool | None = Query(default=None),
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> SuggestionsResponse:
    return await get_context_suggestions(
        db,
        ctx.user,
        ctx.profile,
        settings,
        opt_out_override=opt_out,
    )


@router.post("/opt-out")
async def update_suggestions_opt_out(
    payload: SuggestionsOptOutRequest,
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> dict[str, bool]:
    return await set_suggestions_opt_out(db, ctx.profile, payload.opt_out)
