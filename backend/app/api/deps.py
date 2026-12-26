"""Shared FastAPI dependencies for authentication and CSRF protection."""

from __future__ import annotations

from dataclasses import dataclass

from fastapi import Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings, get_settings
from app.core.errors import AppError
from app.core.security import SESSION_COOKIE_NAME, validate_csrf_and_origin
from app.db.session import get_db
from app.models.users import ApiToken, Profile, User
from app.services.auth_service import resolve_user_by_raw_token


@dataclass(frozen=True)
class AuthContext:
    """Verified user, profile, token metadata, and auth mode."""

    user: User
    profile: Profile
    token: ApiToken
    via_cookie: bool


async def get_auth_context(
    request: Request,
    db: AsyncSession = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> AuthContext:
    """Resolve authenticated user via Bearer token or HttpOnly session cookie (+CSRF on writes)."""
    auth_header = request.headers.get("Authorization", "")
    if auth_header:
        if not auth_header.startswith("Bearer "):
            raise AppError(401, "AUTH_REQUIRED", "Malformed Authorization header.")
        raw_token = auth_header[len("Bearer ") :].strip()
        if not raw_token:
            raise AppError(401, "AUTH_REQUIRED", "Missing bearer token.")
        user, profile, token_row = await resolve_user_by_raw_token(db, raw_token)
        return AuthContext(user=user, profile=profile, token=token_row, via_cookie=False)

    cookie_token = request.cookies.get(SESSION_COOKIE_NAME)
    if cookie_token:
        validate_csrf_and_origin(request, settings)
        user, profile, token_row = await resolve_user_by_raw_token(db, cookie_token)
        return AuthContext(user=user, profile=profile, token=token_row, via_cookie=True)

    raise AppError(
        401,
        "AUTH_REQUIRED",
        "Authentication required.",
        suggestion="Sign in or supply an Authorization: Bearer token.",
    )
