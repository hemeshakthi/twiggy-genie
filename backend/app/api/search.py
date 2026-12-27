"""Dish search API endpoint."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import AuthContext, get_auth_context
from app.core.config import Settings, get_settings
from app.db.session import get_db
from app.schemas.auth import AllergenType, DietType
from app.schemas.catalogue import SearchResponse
from app.services.extras_service import record_recent_search
from app.services.search_service import search_dishes

router = APIRouter(prefix="/api", tags=["search"])


@router.get("/search", response_model=SearchResponse)
async def search_catalogue(
    q: str | None = None,
    city: str | None = None,
    cuisine: str | None = None,
    diet: DietType | None = None,
    exclude_allergens: list[AllergenType] | None = Query(default=None),
    max_price: int | None = Query(default=None, gt=0),
    min_rating: float | None = Query(default=None, ge=0.0, le=5.0),
    max_eta: int | None = Query(default=None, gt=0, le=180),
    min_spice: int | None = Query(default=None, ge=0, le=5),
    max_spice: int | None = Query(default=None, ge=0, le=5),
    open_only: bool = True,
    sort: str = Query(default="relevance", pattern="^(relevance|price|eta|rating)$"),
    limit: int = Query(default=20, ge=1, le=60),
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> SearchResponse:
    resp = await search_dishes(
        db,
        ctx.profile,
        settings,
        q=q,
        city=city,
        cuisine=cuisine,
        diet=diet,
        exclude_allergens=exclude_allergens,
        max_price=max_price,
        min_rating=min_rating,
        max_eta=max_eta,
        min_spice=min_spice,
        max_spice=max_spice,
        open_only=open_only,
        sort=sort,
        limit=limit,
    )
    if q and q.strip() and ctx.token.kind != "eval_token":
        await record_recent_search(db, ctx.user, q, city or ctx.profile.city)
    return resp
