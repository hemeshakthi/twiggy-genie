"""Restaurant discovery and menu API endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import AuthContext, get_auth_context
from app.core.config import Settings, get_settings
from app.db.session import get_db
from app.models.catalogue import Dish, Restaurant
from app.schemas.catalogue import MenuResponse, RestaurantOut
from app.services.eta import calculate_eta_minutes, resolve_city_center
from app.services.policy import sql_eligibility_params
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


@router.get("/compare")
async def compare_restaurants(
    ids: str = Query(min_length=1, description="Comma-separated restaurant IDs (2-3 recommended)"),
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> dict[str, object]:
    """Compare up to 3 restaurants using real database fields and user eligibility counts."""
    id_list = [x.strip() for x in ids.split(",") if x.strip()][:3]
    if not id_list:
        return {"restaurants": [], "eta_basis": "city-centre estimate"}

    rows = (
        await db.execute(
            select(
                Restaurant.id,
                Restaurant.name,
                Restaurant.city,
                Restaurant.cuisine,
                Restaurant.lat,
                Restaurant.lng,
                Restaurant.rating,
                Restaurant.open_hours,
                Restaurant.is_open,
                Restaurant.price_band,
            ).where(Restaurant.id.in_(id_list))
        )
    ).all()

    allowed_veg, require_jain, excluded_alg = sql_eligibility_params(
        diet=ctx.profile.diet,
        profile_allergens=ctx.profile.allergens,
    )
    compared = []
    for r in rows:
        same_city = r.city.lower() == ctx.profile.city.lower()
        if same_city:
            u_lat, u_lng = ctx.profile.lat, ctx.profile.lng
            eta_basis = "saved address" if ctx.profile.default_address_id else "city-centre estimate"
        else:
            _, u_lat, u_lng = await resolve_city_center(db, r.city)
            eta_basis = "city-centre estimate"

        dish_rows = (
            await db.execute(
                select(
                    func.count(Dish.id).label("elig_count"),
                    func.min(Dish.prep_minutes).label("min_prep"),
                ).where(
                    Dish.restaurant_id == r.id,
                    Dish.is_available.is_(True),
                    Dish.veg_type.in_(allowed_veg),
                    Dish.jain_friendly.is_(True) if require_jain else True,
                    ~Dish.allergens.overlap(excluded_alg) if excluded_alg else True,
                )
            )
        ).first()
        elig_count = int(dish_rows.elig_count or 0) if dish_rows else 0
        min_prep = int(dish_rows.min_prep or 15) if dish_rows and dish_rows.min_prep else 15
        eta_min = calculate_eta_minutes(
            min_prep, u_lat, u_lng, float(r.lat), float(r.lng), speed_kmh=settings.eta_speed_kmh
        )
        compared.append(
            {
                "id": r.id,
                "name": r.name,
                "city": r.city,
                "cuisine": r.cuisine,
                "rating": float(r.rating) if r.rating is not None else None,
                "eta_minutes": eta_min,
                "eta_basis": eta_basis,
                "price_band": int(r.price_band),
                "open_hours": r.open_hours,
                "is_open": bool(r.is_open),
                "eligible_dish_count": elig_count if r.is_open else 0,
            }
        )
    return {"restaurants": compared}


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
