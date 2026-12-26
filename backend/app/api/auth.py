"""Web signup, login, and logout endpoints."""

from __future__ import annotations

import secrets

from fastapi import APIRouter, Depends, Request, Response
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import AuthContext, get_auth_context
from app.core.config import Settings, get_settings
from app.core.rate_limit import client_ip, enforce_rate_limit
from app.core.security import SESSION_COOKIE_NAME, clear_session_cookies, set_session_cookies
from app.db.session import get_db
from app.schemas.auth import AuthSessionResponse, LoginRequest, SignupRequest
from app.services.auth_service import authenticate_user, register_user, revoke_raw_token

router = APIRouter(prefix="/api", tags=["auth"])


@router.post("/signup", status_code=201, response_model=AuthSessionResponse)
async def signup(
    payload: SignupRequest,
    request: Request,
    response: Response,
    db: AsyncSession = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> AuthSessionResponse:
    await enforce_rate_limit(
        db,
        scope="signup",
        subject=client_ip(request),
        limit=settings.signup_rate_limit_per_min,
        window_seconds=60,
    )
    profile_out, raw_session = await register_user(db, payload, settings)
    csrf_token = secrets.token_urlsafe(24)
    set_session_cookies(
        response,
        raw_session_token=raw_session,
        csrf_token=csrf_token,
        settings=settings,
    )
    return AuthSessionResponse(user=profile_out, csrf_token=csrf_token)


@router.post("/login", response_model=AuthSessionResponse)
async def login(
    payload: LoginRequest,
    request: Request,
    response: Response,
    db: AsyncSession = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> AuthSessionResponse:
    await enforce_rate_limit(
        db,
        scope="login",
        subject=client_ip(request),
        limit=settings.login_rate_limit_per_min,
        window_seconds=60,
    )
    profile_out, raw_session = await authenticate_user(db, payload, settings)
    csrf_token = secrets.token_urlsafe(24)
    set_session_cookies(
        response,
        raw_session_token=raw_session,
        csrf_token=csrf_token,
        settings=settings,
    )
    return AuthSessionResponse(user=profile_out, csrf_token=csrf_token)


@router.post("/logout")
async def logout(
    request: Request,
    response: Response,
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> dict[str, bool]:
    raw_cookie = request.cookies.get(SESSION_COOKIE_NAME)
    if raw_cookie:
        await revoke_raw_token(db, raw_cookie)
    clear_session_cookies(response)
    return {"ok": True}
