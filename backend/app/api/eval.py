"""Exact evaluator token endpoint (`POST /api/eval/token`)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings, get_settings
from app.core.rate_limit import client_ip, enforce_rate_limit
from app.db.session import get_db
from app.schemas.auth import EvalTokenRequest, EvalTokenResponse
from app.services.auth_service import create_eval_user_token

router = APIRouter(prefix="/api/eval", tags=["eval"])


@router.post("/token", response_model=EvalTokenResponse)
async def issue_eval_token(
    payload: EvalTokenRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> EvalTokenResponse:
    await enforce_rate_limit(
        db,
        scope="eval_token",
        subject=client_ip(request),
        limit=settings.eval_rate_limit_per_min,
        window_seconds=60,
    )
    token = await create_eval_user_token(db, payload, settings)
    return EvalTokenResponse(token=token)
