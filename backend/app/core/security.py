"""Password hashing, cryptographic token hashing, web session cookies, and CSRF checks."""

from __future__ import annotations

import asyncio
import hashlib
import hmac
import secrets
from urllib.parse import urlparse

from fastapi import Request, Response

from app.core.config import Settings
from app.core.errors import AppError

SESSION_COOKIE_NAME = "twiggy_session"
CSRF_COOKIE_NAME = "twiggy_csrf"
CSRF_HEADER_NAME = "X-CSRF-Token"

_SCRYPT_N = 2**14
_SCRYPT_R = 8
_SCRYPT_P = 1


def _hash_password_sync(password: str) -> str:
    salt = secrets.token_bytes(16)
    digest = hashlib.scrypt(
        password.encode("utf-8"),
        salt=salt,
        n=_SCRYPT_N,
        r=_SCRYPT_R,
        p=_SCRYPT_P,
    )
    return f"scrypt${salt.hex()}${digest.hex()}"


def _verify_password_sync(password: str, stored_hash: str) -> bool:
    parts = stored_hash.split("$")
    if len(parts) != 3 or parts[0] != "scrypt":
        return False
    salt = bytes.fromhex(parts[1])
    expected = bytes.fromhex(parts[2])
    candidate = hashlib.scrypt(
        password.encode("utf-8"),
        salt=salt,
        n=_SCRYPT_N,
        r=_SCRYPT_R,
        p=_SCRYPT_P,
    )
    return hmac.compare_digest(candidate, expected)


async def hash_password(password: str) -> str:
    """Hash password in a worker thread so async loop is never blocked."""
    return await asyncio.to_thread(_hash_password_sync, password)


async def verify_password(password: str, stored_hash: str) -> bool:
    """Verify password in a worker thread using constant-time comparison."""
    return await asyncio.to_thread(_verify_password_sync, password, stored_hash)


def generate_raw_token() -> str:
    """Create a high-entropy bearer or session token."""
    return secrets.token_urlsafe(32)


def hash_token(raw_token: str) -> str:
    """Hash raw token with SHA-256 for storage and constant-time DB lookup."""
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


def set_session_cookies(
    response: Response,
    *,
    raw_session_token: str,
    csrf_token: str,
    settings: Settings,
) -> None:
    """Attach HttpOnly session cookie and readable CSRF double-submit cookie."""
    max_age = settings.web_session_ttl_days * 86400
    response.set_cookie(
        key=SESSION_COOKIE_NAME,
        value=raw_session_token,
        max_age=max_age,
        httponly=True,
        secure=settings.cookie_secure,
        samesite="lax",
        path="/",
    )
    response.set_cookie(
        key=CSRF_COOKIE_NAME,
        value=csrf_token,
        max_age=max_age,
        httponly=False,
        secure=settings.cookie_secure,
        samesite="lax",
        path="/",
    )


def clear_session_cookies(response: Response) -> None:
    """Clear web auth and CSRF cookies."""
    response.delete_cookie(SESSION_COOKIE_NAME, path="/")
    response.delete_cookie(CSRF_COOKIE_NAME, path="/")


def validate_csrf_and_origin(request: Request, settings: Settings) -> None:
    """Enforce CSRF double-submit token and Origin check on cookie-authenticated writes."""
    if request.method in ("GET", "HEAD", "OPTIONS"):
        return

    origin = request.headers.get("Origin")
    if origin:
        allowed = set(settings.cors_origin_list)
        base = urlparse(settings.app_base_url)
        allowed.add(f"{base.scheme}://{base.netloc}")
        req_host = request.headers.get("x-forwarded-host") or request.headers.get("host")
        if req_host:
            proto = request.headers.get("x-forwarded-proto") or request.url.scheme
            allowed.add(f"{proto}://{req_host}")
        if origin not in allowed:
            raise AppError(
                403,
                "ORIGIN_DENIED",
                "Request origin is not permitted.",
                suggestion="Access Twiggy from the authorised application origin.",
            )

    csrf_cookie = request.cookies.get(CSRF_COOKIE_NAME)
    csrf_header = request.headers.get(CSRF_HEADER_NAME)
    if not csrf_cookie or not csrf_header or not hmac.compare_digest(csrf_cookie, csrf_header):
        raise AppError(
            403,
            "CSRF_FAILED",
            "Missing or invalid CSRF token.",
            suggestion="Refresh the page and try again.",
        )
