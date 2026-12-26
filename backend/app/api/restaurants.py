"""Restaurant discovery and menu API endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import AuthContext, get_auth_context
from app.core.config import Settings, get_settings
from app.db.session import get_db
from app.schemas.catalogue import MenuResponse, RestaurantOut
from app.services.search_service import get_restaurant_menu, list_restaurants

router = APIRouter(prefix="/api/restaurants", tags=["restaurants"])


@router.get("")
async def get_restaurants(
    city: str | None = None,
    cuisine: str | None = None,
    min_rating: float | None = Query(default=None, ge=0.0, le=5.0),
    max_eta: int | None = Query(default=None, gt=0, le=180),
    is_open: bool | None = None,
    pure_veg: bool = False,
    sort: str = Query(default="rating", pattern="^(rating|eta|price_band|name)$"),
    limit: int = Query(default=20, ge=1, le=120),
    offset: int = Query(default=0, ge=0),
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> dict[str, object]:
    items, total, eta_basis = await list_restaurants(
        db,
        ctx.profile,
        settings,
        city=city,
        cuisine=cuisine,
        min_rating=min_rating,
        max_eta=max_eta,
        is_open=is_open,
        pure_veg=pure_veg,
        sort=sort,
        limit=limit,
        offset=offset,
    )
    return {
        "restaurants": [RestaurantOut.model_validate(i).model_dump() for i in items],
        "total": total,
        "eta_basis": eta_basis,
    }


@router.get("/{restaurant_id}/menu", response_model=MenuResponse)
async def read_restaurant_menu(
    restaurant_id: str,
    q: str | None = None,
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> MenuResponse:
    return await get_restaurant_menu(
        db,
        restaurant_id,
        ctx.profile,
        settings,
        query=q,
    )
