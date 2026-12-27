"""Authentication, evaluator token provisioning, profile, address, and MCP token services."""

from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone

from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.core.errors import AppError
from app.core.security import generate_raw_token, hash_password, hash_token, verify_password
from app.models.users import Address, ApiToken, Profile, User
from app.schemas.auth import (
    AddressCreateRequest,
    AddressOut,
    EvalTokenRequest,
    LoginRequest,
    ProfileOut,
    ProfileUpdateRequest,
    SignupRequest,
    TokenCreateRequest,
    TokenCreatedResponse,
    TokenListItem,
)
from app.services.cart_service import revoke_active_confirmations
from app.services.eta import resolve_city_center

def _eta_basis(profile: Profile) -> str:
    return "saved address" if profile.default_address_id else "city-centre estimate"

def build_profile_out(user: User, profile: Profile, *, preview_revoked: bool = False) -> ProfileOut:
    """Serialize User + Profile into ProfileOut."""
    return ProfileOut(
        user_id=user.id,
        email=user.email,
        is_eval=user.is_eval,
        diet=profile.diet,
        allergens=list(profile.allergens),
        city=profile.city,
        lat=profile.lat,
        lng=profile.lng,
        budget=profile.budget,
        default_address_id=profile.default_address_id,
        require_app_approval=profile.require_app_approval,
        timezone=profile.timezone,
        eta_basis=_eta_basis(profile),
        preview_revoked=preview_revoked,
    )

async def _issue_token(
    db: AsyncSession,
    *,
    user_id: uuid.UUID,
    kind: str,
    label: str,
    ttl_days: int,
) -> tuple[ApiToken, str]:
    raw = generate_raw_token()
    now = datetime.now(timezone.utc)
    row = ApiToken(
        token_hash=hash_token(raw),
        prefix=raw[:8],
        user_id=user_id,
        kind=kind,
        label=label,
        expires_at=now + timedelta(days=ttl_days),
    )
    db.add(row)
    await db.flush()
    return row, raw

async def register_user(
    db: AsyncSession,
    payload: SignupRequest,
    settings: Settings,
) -> tuple[ProfileOut, str]:
    """Create web user + profile + optional default address + web session token."""
    canonical_city, center_lat, center_lng = await resolve_city_center(db, payload.city)
    pw_hash = await hash_password(payload.password)

    user = User(email=payload.email.strip().lower(), password_hash=pw_hash, is_eval=False)
    db.add(user)
    try:
        await db.flush()
    except IntegrityError as exc:
        await db.rollback()
        raise AppError(
            409,
            "EMAIL_EXISTS",
            "An account with this email already exists.",
            field="email",
            suggestion="Log in instead or use a different email address.",
        ) from exc

    use_lat = payload.lat if payload.lat is not None else center_lat
    use_lng = payload.lng if payload.lng is not None else center_lng

    profile = Profile(
        user_id=user.id,
        diet=payload.diet,
        allergens=sorted(set(payload.allergens)),
        city=canonical_city,
        lat=use_lat,
        lng=use_lng,
        budget=payload.budget,
        require_app_approval=False,
    )
    db.add(profile)
    await db.flush()

    if payload.address_text:
        addr = Address(
            user_id=user.id,
            label=(payload.address_label or "Default").strip(),
            address_text=payload.address_text.strip(),
            city=canonical_city,
            lat=use_lat,
            lng=use_lng,
            is_default=True,
        )
        db.add(addr)
        await db.flush()
        profile.default_address_id = addr.id

    _, raw_session = await _issue_token(
        db,
        user_id=user.id,
        kind="web_session",
        label="web",
        ttl_days=settings.web_session_ttl_days,
    )
    await db.commit()
    return build_profile_out(user, profile), raw_session

async def authenticate_user(
    db: AsyncSession,
    payload: LoginRequest,
    settings: Settings,
) -> tuple[ProfileOut, str]:
    """Authenticate email/password user and issue a fresh web session token."""
    email = payload.email.strip().lower()
    row = (
        await db.execute(
            select(User, Profile)
            .join(Profile, Profile.user_id == User.id)
            .where(User.email.ilike(email))
        )
    ).first()

    if row is None or not row[0].password_hash:
        raise AppError(401, "AUTH_FAILED", "Invalid email or password.")

    user, profile = row[0], row[1]
    if not await verify_password(payload.password, user.password_hash):
        raise AppError(401, "AUTH_FAILED", "Invalid email or password.")

    _, raw_session = await _issue_token(
        db,
        user_id=user.id,
        kind="web_session",
        label="web",
        ttl_days=settings.web_session_ttl_days,
    )
    await db.commit()
    return build_profile_out(user, profile), raw_session

async def create_eval_user_token(
    db: AsyncSession,
    payload: EvalTokenRequest,
    settings: Settings,
) -> str:
    """Exact evaluator contract: create fresh user with profile and return MCP bearer token."""
    canonical_city, center_lat, center_lng = await resolve_city_center(db, payload.city)
    user = User(email=None, password_hash=None, is_eval=True)
    db.add(user)
    await db.flush()

    profile = Profile(
        user_id=user.id,
        diet=payload.diet,
        allergens=sorted(set(payload.allergens)),
        city=canonical_city,
        lat=center_lat,
        lng=center_lng,
        budget=payload.budget,
        require_app_approval=False,
    )
    db.add(profile)
    _, raw_token = await _issue_token(
        db,
        user_id=user.id,
        kind="eval_token",
        label="eval",
        ttl_days=settings.token_ttl_days,
    )
    await db.commit()
    return raw_token

async def resolve_user_by_raw_token(
    db: AsyncSession,
    raw_token: str,
) -> tuple[User, Profile, ApiToken]:
    """Validate bearer or session token hash, expiry, and revocation status."""
    digest = hash_token(raw_token)
    row = (
        await db.execute(
            select(User, Profile, ApiToken)
            .join(Profile, Profile.user_id == User.id)
            .join(ApiToken, ApiToken.user_id == User.id)
            .where(ApiToken.token_hash == digest)
        )
    ).first()

    if row is None:
        raise AppError(401, "AUTH_REQUIRED", "Invalid authentication token.")

    user, profile, token_row = row[0], row[1], row[2]
    now = datetime.now(timezone.utc)
    if token_row.revoked_at is not None:
        raise AppError(401, "TOKEN_REVOKED", "Authentication token has been revoked.")
    if token_row.expires_at <= now:
        raise AppError(401, "TOKEN_EXPIRED", "Authentication token has expired.")

    if token_row.last_used_at is None or (now - token_row.last_used_at).total_seconds() >= 300:
        token_row.last_used_at = now
        await db.commit()
    return user, profile, token_row

async def revoke_raw_token(db: AsyncSession, raw_token: str) -> None:
    """Revoke a session token immediately on logout."""
    digest = hash_token(raw_token)
    await db.execute(
        update(ApiToken)
        .where(ApiToken.token_hash == digest, ApiToken.revoked_at.is_(None))
        .values(revoked_at=datetime.now(timezone.utc))
    )
    await db.commit()

async def update_user_profile(
    db: AsyncSession,
    user: User,
    profile: Profile,
    payload: ProfileUpdateRequest,
) -> ProfileOut:
    """Update authenticated user's profile with city & default-address ownership checks."""
    if payload.diet is not None:
        profile.diet = payload.diet
    if payload.allergens is not None:
        profile.allergens = sorted(set(payload.allergens))
    if payload.budget is not None:
        profile.budget = payload.budget
    if payload.require_app_approval is not None:
        profile.require_app_approval = payload.require_app_approval

    if payload.city is not None:
        canonical_city, center_lat, center_lng = await resolve_city_center(db, payload.city)
        if canonical_city != profile.city:
            profile.city = canonical_city
            profile.lat = center_lat
            profile.lng = center_lng
            profile.default_address_id = None

    if payload.default_address_id is not None:
        addr = (
            await db.execute(
                select(Address).where(
                    Address.id == payload.default_address_id,
                    Address.user_id == user.id,
                )
            )
        ).scalar_one_or_none()
        if addr is None:
            raise AppError(
                404,
                "NOT_FOUND",
                "Address not found for current user.",
                field="default_address_id",
            )
        profile.default_address_id = addr.id
        profile.city = addr.city
        profile.lat = addr.lat
        profile.lng = addr.lng

    revoked = await revoke_active_confirmations(db, user.id, reason="profile_updated")
    await db.commit()
    await db.refresh(profile)
    return build_profile_out(user, profile, preview_revoked=revoked)

async def list_addresses(db: AsyncSession, user_id: uuid.UUID) -> list[AddressOut]:
    rows = (
        await db.execute(
            select(Address)
            .where(Address.user_id == user_id)
            .order_by(Address.is_default.desc(), Address.created_at.desc())
        )
    ).scalars().all()
    return [
        AddressOut(
            id=r.id,
            label=r.label,
            address_text=r.address_text,
            city=r.city,
            lat=r.lat,
            lng=r.lng,
            is_default=r.is_default,
            created_at=r.created_at,
        )
        for r in rows
    ]

async def create_address(
    db: AsyncSession,
    user: User,
    profile: Profile,
    payload: AddressCreateRequest,
) -> AddressOut:
    target_city_raw = payload.city or profile.city
    canonical_city, center_lat, center_lng = await resolve_city_center(db, target_city_raw)
    lat = payload.lat if payload.lat is not None else center_lat
    lng = payload.lng if payload.lng is not None else center_lng

    if payload.is_default:
        await db.execute(
            update(Address).where(Address.user_id == user.id).values(is_default=False)
        )

    addr = Address(
        user_id=user.id,
        label=payload.label.strip(),
        address_text=payload.address_text.strip(),
        city=canonical_city,
        lat=lat,
        lng=lng,
        is_default=payload.is_default,
    )
    db.add(addr)
    await db.flush()

    revoked = False
    if payload.is_default:
        profile.default_address_id = addr.id
        profile.city = canonical_city
        profile.lat = lat
        profile.lng = lng
        revoked = await revoke_active_confirmations(db, user.id, reason="address_updated")

    await db.commit()
    await db.refresh(addr)
    return AddressOut(
        id=addr.id,
        label=addr.label,
        address_text=addr.address_text,
        city=addr.city,
        lat=addr.lat,
        lng=addr.lng,
        is_default=addr.is_default,
        created_at=addr.created_at,
        preview_revoked=revoked,
    )

async def delete_address(
    db: AsyncSession,
    user: User,
    profile: Profile,
    address_id: uuid.UUID,
) -> bool:
    addr = (
        await db.execute(
            select(Address).where(Address.id == address_id, Address.user_id == user.id)
        )
    ).scalar_one_or_none()
    if addr is None:
        raise AppError(404, "NOT_FOUND", "Address not found.")

    was_default = profile.default_address_id == addr.id
    await db.delete(addr)
    revoked = False
    if was_default:
        profile.default_address_id = None
        _, center_lat, center_lng = await resolve_city_center(db, profile.city)
        profile.lat = center_lat
        profile.lng = center_lng
        revoked = await revoke_active_confirmations(db, user.id, reason="address_deleted")
    await db.commit()
    return revoked

async def create_personal_token(
    db: AsyncSession,
    user_id: uuid.UUID,
    payload: TokenCreateRequest,
) -> TokenCreatedResponse:
    row, raw = await _issue_token(
        db,
        user_id=user_id,
        kind="mcp_personal",
        label=payload.label.strip(),
        ttl_days=payload.expires_in_days,
    )
    await db.commit()
    return TokenCreatedResponse(
        id=row.id,
        label=row.label,
        prefix=row.prefix,
        expires_at=row.expires_at,
        token_once=raw,
    )

async def list_personal_tokens(db: AsyncSession, user_id: uuid.UUID) -> list[TokenListItem]:
    now = datetime.now(timezone.utc)
    rows = (
        await db.execute(
            select(ApiToken)
            .where(ApiToken.user_id == user_id, ApiToken.kind == "mcp_personal")
            .order_by(ApiToken.created_at.desc())
        )
    ).scalars().all()
    return [
        TokenListItem(
            id=r.id,
            label=r.label,
            prefix=r.prefix,
            created_at=r.created_at,
            expires_at=r.expires_at,
            revoked_at=r.revoked_at,
            last_used_at=r.last_used_at,
            active=(r.revoked_at is None and r.expires_at > now),
        )
        for r in rows
    ]

async def revoke_personal_token(
    db: AsyncSession,
    user_id: uuid.UUID,
    token_id: uuid.UUID,
) -> None:
    token_row = (
        await db.execute(
            select(ApiToken).where(
                ApiToken.id == token_id,
                ApiToken.user_id == user_id,
                ApiToken.kind == "mcp_personal",
            )
        )
    ).scalar_one_or_none()
    if token_row is None:
        raise AppError(404, "NOT_FOUND", "Token not found.")
    token_row.revoked_at = datetime.now(timezone.utc)
    await db.commit()
