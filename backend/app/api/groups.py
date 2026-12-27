"""Group ordering REST endpoints (`/api/groups*`) supporting both owner & guest participant sessions."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, Query, Request, Response
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import AuthContext, get_auth_context
from app.core.config import Settings, get_settings
from app.core.errors import AppError
from app.core.rate_limit import client_ip, enforce_rate_limit
from app.core.security import (
    CSRF_COOKIE_NAME,
    SESSION_COOKIE_NAME,
    generate_raw_token,
    validate_csrf_and_origin,
)
from app.db.session import get_db
from app.models.users import Profile, User
from app.schemas.catalogue import SearchResponse
from app.schemas.commerce import OrderOut, OrderPreviewResponse
from app.schemas.group_context import (
    CreateGroupRequest,
    CreateGroupResponse,
    GroupItemMutationRequest,
    GroupListItemOut,
    GroupPlaceOrderRequest,
    GroupStateOut,
    JoinGroupRequest,
    JoinGroupResponse,
)
from app.services.auth_service import resolve_user_by_raw_token
from app.services.eta import resolve_city_center
from app.services.group_service import (
    close_group,
    create_group,
    get_group_state,
    join_group_by_invite,
    list_my_groups,
    mutate_group_item,
    place_group_order,
    preview_group_order,
    remove_group_participant,
    resolve_group_actor,
)
from app.services.search_service import get_restaurant_menu, search_dishes

router = APIRouter(prefix="/api/groups", tags=["groups"])

GROUP_TOKEN_COOKIE = "twiggy_group_token"
GROUP_TOKEN_HEADER = "X-Group-Token"


async def _resolve_optional_user(
    request: Request,
    db: AsyncSession,
    settings: Settings,
    *,
    enforce_csrf_on_session_cookie: bool = True,
) -> tuple[User | None, Profile | None, bool]:
    """Resolve authenticated Twiggy user if Authorization or session cookie is present."""
    auth_header = request.headers.get("Authorization", "")
    if auth_header:
        if not auth_header.startswith("Bearer "):
            raise AppError(401, "AUTH_REQUIRED", "Malformed Authorization header.")
        raw_token = auth_header[len("Bearer ") :].strip()
        if not raw_token:
            raise AppError(401, "AUTH_REQUIRED", "Missing bearer token.")
        user, profile, _tok = await resolve_user_by_raw_token(db, raw_token)
        return user, profile, False

    cookie_token = request.cookies.get(SESSION_COOKIE_NAME)
    if cookie_token:
        if enforce_csrf_on_session_cookie:
            validate_csrf_and_origin(request, settings)
        user, profile, _tok = await resolve_user_by_raw_token(db, cookie_token)
        return user, profile, True

    return None, None, False


def _extract_group_token(
    request: Request,
    settings: Settings,
    *,
    user_authenticated: bool,
) -> str | None:
    """Read scoped guest token from X-Group-Token header or HttpOnly twiggy_group_token cookie."""
    hdr = request.headers.get(GROUP_TOKEN_HEADER, "").strip()
    if hdr:
        return hdr
    cookie_val = request.cookies.get(GROUP_TOKEN_COOKIE)
    if cookie_val:
        if not user_authenticated and request.method not in ("GET", "HEAD", "OPTIONS"):
            validate_csrf_and_origin(request, settings)
        return cookie_val.strip()
    return None


def _set_guest_cookies(
    response: Response,
    request: Request,
    raw_participant_token: str,
    settings: Settings,
) -> None:
    """Persist guest participant cookie and ensure a CSRF double-submit cookie exists for browser guests."""
    max_age = max(3600, settings.group_default_expiry_minutes * 60)
    response.set_cookie(
        key=GROUP_TOKEN_COOKIE,
        value=raw_participant_token,
        max_age=max_age,
        httponly=True,
        secure=settings.cookie_secure,
        samesite="lax",
        path="/",
    )
    if not request.cookies.get(CSRF_COOKIE_NAME):
        response.set_cookie(
            key=CSRF_COOKIE_NAME,
            value=generate_raw_token(),
            max_age=max_age,
            httponly=False,
            secure=settings.cookie_secure,
            samesite="lax",
            path="/",
        )


@router.get("", response_model=list[GroupListItemOut])
async def read_my_groups(
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> list[GroupListItemOut]:
    return await list_my_groups(db, ctx.user, settings)


@router.post("", response_model=CreateGroupResponse, status_code=201)
async def create_new_group(
    payload: CreateGroupRequest,
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> CreateGroupResponse:
    return await create_group(db, ctx.user, ctx.profile, settings, payload)


@router.post("/join/{invite_token}", response_model=JoinGroupResponse)
async def join_group(
    invite_token: str,
    payload: JoinGroupRequest,
    request: Request,
    response: Response,
    db: AsyncSession = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> JoinGroupResponse:
    await enforce_rate_limit(
        db,
        scope="group_join",
        subject=client_ip(request),
        limit=settings.group_join_rate_limit_per_min,
        window_seconds=60,
    )
    current_user, _profile, _via_cookie = await _resolve_optional_user(
        request,
        db,
        settings,
        enforce_csrf_on_session_cookie=bool(request.cookies.get(CSRF_COOKIE_NAME)),
    )
    joined = await join_group_by_invite(
        db,
        invite_token,
        payload,
        current_user=current_user,
        settings=settings,
    )
    _set_guest_cookies(response, request, joined.participant_token, settings)
    return joined


@router.get("/{group_id}", response_model=GroupStateOut)
async def read_group_state(
    group_id: uuid.UUID,
    request: Request,
    db: AsyncSession = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> GroupStateOut:
    current_user, _profile, _via_cookie = await _resolve_optional_user(request, db, settings)
    raw_ptok = _extract_group_token(request, settings, user_authenticated=current_user is not None)
    _grp, actor = await resolve_group_actor(
        db,
        group_id,
        current_user=current_user,
        raw_participant_token=raw_ptok,
    )
    return await get_group_state(db, group_id, actor, settings)


@router.get("/{group_id}/catalogue", response_model=SearchResponse)
async def browse_group_catalogue(
    group_id: uuid.UUID,
    request: Request,
    q: str | None = Query(default=None),
    limit: int = Query(default=24, ge=1, le=60),
    db: AsyncSession = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> SearchResponse:
    """Search dishes strictly filtered to this participant's diet/allergens and group city/restaurant."""
    current_user, profile, _via_cookie = await _resolve_optional_user(request, db, settings)
    raw_ptok = _extract_group_token(request, settings, user_authenticated=current_user is not None)
    grp, actor = await resolve_group_actor(
        db,
        group_id,
        current_user=current_user,
        raw_participant_token=raw_ptok,
    )

    owner_prof = (
        await db.execute(select(Profile).where(Profile.user_id == grp.owner_user_id))
    ).scalar_one()
    group_city = owner_prof.city

    if profile is not None and profile.city.lower() == group_city.lower():
        lat, lng, default_addr_id = float(profile.lat), float(profile.lng), profile.default_address_id
    else:
        _canonical_city, lat, lng = await resolve_city_center(db, group_city)
        default_addr_id = None

    participant_profile = Profile(
        user_id=actor.user_id or grp.owner_user_id,
        city=group_city,
        lat=lat,
        lng=lng,
        diet=actor.diet,
        allergens=list(actor.allergens or []),
        budget=grp.per_person_budget,
        default_address_id=default_addr_id,
    )

    if grp.restaurant_id:
        menu = await get_restaurant_menu(db, grp.restaurant_id, participant_profile, settings, query=q)
        warnings = [f"Group cart is locked to {menu.restaurant.name}. Only dishes from this restaurant can be added."]
        if menu.hours_warning:
            warnings.append(menu.hours_warning)
        dishes = menu.dishes[:limit]
        return SearchResponse(
            results=dishes,
            total=len(menu.dishes),
            eta_basis=menu.eta_basis,
            concepts_matched=[],
            empty_reason="No matching dishes on this restaurant's menu." if not dishes else None,
            warnings=warnings,
        )

    return await search_dishes(
        db,
        participant_profile,
        settings,
        q=q,
        open_only=True,
        limit=limit,
    )


@router.post("/{group_id}/items", response_model=GroupStateOut)
async def mutate_items(
    group_id: uuid.UUID,
    payload: GroupItemMutationRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> GroupStateOut:
    current_user, _profile, _via_cookie = await _resolve_optional_user(request, db, settings)
    raw_ptok = _extract_group_token(request, settings, user_authenticated=current_user is not None)
    _grp, actor = await resolve_group_actor(
        db,
        group_id,
        current_user=current_user,
        raw_participant_token=raw_ptok,
    )
    return await mutate_group_item(db, group_id, actor, payload, settings)


@router.delete("/{group_id}/members/{participant_id}", response_model=GroupStateOut)
async def remove_member(
    group_id: uuid.UUID,
    participant_id: uuid.UUID,
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> GroupStateOut:
    _grp, actor = await resolve_group_actor(
        db,
        group_id,
        current_user=ctx.user,
        raw_participant_token=None,
    )
    return await remove_group_participant(db, group_id, actor, participant_id, settings)


@router.post("/{group_id}/close", response_model=GroupStateOut)
async def close_group_session(
    group_id: uuid.UUID,
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> GroupStateOut:
    _grp, actor = await resolve_group_actor(
        db,
        group_id,
        current_user=ctx.user,
        raw_participant_token=None,
    )
    return await close_group(db, group_id, actor, settings)


@router.post("/{group_id}/preview", response_model=OrderPreviewResponse)
async def preview_group(
    group_id: uuid.UUID,
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> OrderPreviewResponse:
    _grp, actor = await resolve_group_actor(
        db,
        group_id,
        current_user=ctx.user,
        raw_participant_token=None,
    )
    return await preview_group_order(db, group_id, actor, ctx.user, ctx.profile, settings)


@router.post("/{group_id}/orders", response_model=OrderOut)
async def place_group(
    group_id: uuid.UUID,
    payload: GroupPlaceOrderRequest,
    response: Response,
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> OrderOut:
    _grp, actor = await resolve_group_actor(
        db,
        group_id,
        current_user=ctx.user,
        raw_participant_token=None,
    )
    order_out, created = await place_group_order(
        db,
        group_id,
        actor,
        ctx.user,
        ctx.profile,
        settings,
        payload,
    )
    response.status_code = 201 if created else 200
    return order_out
