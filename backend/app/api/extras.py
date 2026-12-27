"""Phase 12 Extras REST endpoints (`/api/favourites*`, `/api/recent-searches*`, `/api/saved-meals*`, `/api/notices*`)."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Body, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import AuthContext, get_auth_context
from app.core.config import Settings, get_settings
from app.db.session import get_db
from app.schemas.extras import (
    CreateSavedMealRequest,
    FavouritesListOut,
    FavouriteToggleRequest,
    LoadSavedMealRequest,
    LoadSavedMealResponse,
    NoticesListOut,
    RecentSearchOut,
    RecordSearchRequest,
    SavedMealOut,
)
from app.services.extras_service import (
    add_favourite,
    clear_favourites,
    clear_recent_searches,
    create_saved_meal,
    delete_recent_search,
    delete_saved_meal,
    dismiss_notice,
    list_favourites,
    list_notices,
    list_recent_searches,
    list_saved_meals,
    load_saved_meal_into_cart,
    record_recent_search,
    remove_favourite,
)

router = APIRouter(prefix="/api", tags=["extras"])


@router.get("/favourites", response_model=FavouritesListOut)
async def get_favourites(
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> FavouritesListOut:
    return await list_favourites(db, ctx.user, ctx.profile, settings)


@router.post("/favourites", status_code=201, response_model=FavouritesListOut)
async def save_favourite(
    payload: FavouriteToggleRequest,
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> FavouritesListOut:
    return await add_favourite(db, ctx.user, ctx.profile, settings, payload)


@router.delete("/favourites/{target_type}/{target_id}")
async def delete_favourite(
    target_type: str,
    target_id: str,
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> dict[str, bool]:
    return await remove_favourite(db, ctx.user, target_type, target_id)


@router.delete("/favourites")
async def wipe_favourites(
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> dict[str, bool]:
    return await clear_favourites(db, ctx.user)


@router.get("/recent-searches", response_model=list[RecentSearchOut])
async def get_recent_searches(
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> list[RecentSearchOut]:
    return await list_recent_searches(db, ctx.user)


@router.post("/recent-searches", status_code=201, response_model=list[RecentSearchOut])
async def post_recent_search(
    payload: RecordSearchRequest,
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> list[RecentSearchOut]:
    await record_recent_search(db, ctx.user, payload.query_text, payload.city or ctx.profile.city)
    return await list_recent_searches(db, ctx.user)


@router.delete("/recent-searches/{search_id}")
async def remove_recent_search(
    search_id: uuid.UUID,
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> dict[str, bool]:
    return await delete_recent_search(db, ctx.user, search_id)


@router.delete("/recent-searches")
async def wipe_recent_searches(
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> dict[str, bool]:
    return await clear_recent_searches(db, ctx.user)


@router.get("/saved-meals", response_model=list[SavedMealOut])
async def get_saved_meals(
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> list[SavedMealOut]:
    return await list_saved_meals(db, ctx.user, ctx.profile)


@router.post("/saved-meals", status_code=201, response_model=SavedMealOut)
async def save_meal_combo(
    payload: CreateSavedMealRequest,
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> SavedMealOut:
    return await create_saved_meal(db, ctx.user, ctx.profile, payload)


@router.delete("/saved-meals/{meal_id}")
async def remove_saved_meal(
    meal_id: uuid.UUID,
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> dict[str, bool]:
    return await delete_saved_meal(db, ctx.user, meal_id)


@router.post("/saved-meals/{meal_id}/load", response_model=LoadSavedMealResponse)
async def load_saved_meal(
    meal_id: uuid.UUID,
    payload: LoadSavedMealRequest = Body(default_factory=LoadSavedMealRequest),
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> LoadSavedMealResponse:
    return await load_saved_meal_into_cart(
        db,
        ctx.user,
        ctx.profile,
        settings,
        meal_id,
        replace=payload.replace,
    )


@router.get("/notices", response_model=NoticesListOut)
async def get_notices(
    include_dismissed: bool = Query(default=False),
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> NoticesListOut:
    return await list_notices(db, ctx.user, include_dismissed=include_dismissed)


@router.post("/notices/{notice_key}/dismiss")
async def dismiss_single_notice(
    notice_key: str,
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> dict[str, bool]:
    return await dismiss_notice(db, ctx.user, notice_key)
