"""Layered concept retrieval, SQL hard filtering, ranking, and restaurant/menu queries."""

from __future__ import annotations

from sqlalchemy import func, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.core.errors import AppError
from app.models.catalogue import Dish, FoodOntology, Restaurant
from app.models.users import Profile
from app.schemas.catalogue import DishOut, MenuResponse, RestaurantOut, SearchResponse
from app.services.eta import calculate_eta_minutes, resolve_city_center
from app.services.policy import (
    ALLERGENS,
    blocked_reasons,
    parse_open_hours_ist,
    sql_eligibility_params,
)

_DIET_STRICTNESS = {"nonveg": 0, "eggetarian": 1, "veg": 2, "jain": 3}


def _eta_basis(profile: Profile) -> str:
    return "saved address" if profile.default_address_id else "city-centre estimate"


def _effective_diet(profile_diet: str, requested_diet: str | None) -> str:
    """Allow tightening diet only; chat/query parameters never relax profile diet."""
    if not requested_diet or requested_diet not in _DIET_STRICTNESS:
        return profile_diet
    if profile_diet == "jain":
        return "jain"
    if _DIET_STRICTNESS[requested_diet] > _DIET_STRICTNESS[profile_diet]:
        return requested_diet
    return profile_diet


async def match_concepts(
    db: AsyncSession,
    raw_query: str,
) -> tuple[list[str], dict[str, list[str]], dict[str, float]]:
    """Run exact, alias, FTS, and pg_trgm concept channels and fuse with RRF (k=60)."""
    q = " ".join(raw_query.strip().lower().split())
    if not q:
        return [], {}, {}

    channels: dict[str, str] = {
        "exact": """
            SELECT concept_id, 2.0::float AS strength
            FROM food_ontology
            WHERE lower(canonical_name) = :q
        """,
        "alias": """
            SELECT concept_id, 2.0::float AS strength
            FROM food_ontology
            WHERE :q = ANY(aliases)
        """,
        "text": """
            SELECT concept_id,
                   (1.0 + ts_rank(to_tsvector('simple', canonical_name), plainto_tsquery('simple', :q)))::float AS strength
            FROM food_ontology
            WHERE to_tsvector('simple', canonical_name) @@ plainto_tsquery('simple', :q)
            ORDER BY strength DESC, canonical_name
        """,
        "fuzzy": """
            SELECT concept_id, s::float AS strength
            FROM (
                SELECT concept_id,
                       canonical_name,
                       GREATEST(
                           word_similarity(lower(canonical_name), :q),
                           word_similarity(:q, lower(canonical_name)),
                           COALESCE((SELECT MAX(word_similarity(a, :q)) FROM unnest(aliases) a), 0)
                       ) AS s
                FROM food_ontology
            ) sub
            WHERE s > 0.35
            ORDER BY s DESC, canonical_name
            LIMIT 10
        """,
    }

    rrf_scores: dict[str, float] = {}
    matched_by: dict[str, list[str]] = {}
    best_strength: dict[str, float] = {}

    for channel, sql in channels.items():
        rows = (await db.execute(text(sql), {"q": q})).mappings().all()
        for rank, row in enumerate(rows, start=1):
            cid = str(row["concept_id"])
            rrf_scores[cid] = rrf_scores.get(cid, 0.0) + 1.0 / (60.0 + rank)
            matched_by.setdefault(cid, []).append(channel)
            best_strength[cid] = max(best_strength.get(cid, 0.0), float(row["strength"]))

    # Exact or alias matches take priority when present so e.g. chicken biryani outranks veg biryani.
    ordered = sorted(
        rrf_scores.keys(),
        key=lambda cid: (
            -int("exact" in matched_by[cid] or "alias" in matched_by[cid]),
            -best_strength[cid],
            -rrf_scores[cid],
            cid,
        ),
    )
    return ordered, matched_by, best_strength


async def list_restaurants(
    db: AsyncSession,
    profile: Profile,
    settings: Settings,
    *,
    city: str | None = None,
    cuisine: str | None = None,
    min_rating: float | None = None,
    max_eta: int | None = None,
    is_open: bool | None = None,
    pure_veg: bool = False,
    sort: str = "rating",
    limit: int = 20,
    offset: int = 0,
) -> tuple[list[RestaurantOut], int, str]:
    """List restaurants with real SQL filters, ETA calculation, and zero description exposure."""
    if city:
        target_city, ref_lat, ref_lng = await resolve_city_center(db, city)
        eta_basis = _eta_basis(profile) if target_city == profile.city else "city-centre estimate"
        user_lat = profile.lat if target_city == profile.city else ref_lat
        user_lng = profile.lng if target_city == profile.city else ref_lng
    else:
        target_city = profile.city
        user_lat, user_lng = profile.lat, profile.lng
        eta_basis = _eta_basis(profile)

    stmt = (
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
            func.min(Dish.prep_minutes).label("min_prep"),
        )
        .join(Dish, Dish.restaurant_id == Restaurant.id)
        .where(func.lower(Restaurant.city) == target_city.lower())
        .group_by(Restaurant.id)
    )

    if cuisine:
        stmt = stmt.where(func.lower(Restaurant.cuisine) == cuisine.strip().lower())
    if min_rating is not None:
        stmt = stmt.where(Restaurant.rating >= min_rating)
    if is_open is not None:
        stmt = stmt.where(Restaurant.is_open == is_open)
    if pure_veg:
        non_veg_subq = (
            select(Dish.restaurant_id)
            .where(Dish.veg_type != "veg")
            .distinct()
        )
        stmt = stmt.where(~Restaurant.id.in_(non_veg_subq))

    rows = (await db.execute(stmt)).all()
    items: list[RestaurantOut] = []
    for r in rows:
        eta_min = calculate_eta_minutes(
            int(r.min_prep or 15),
            user_lat,
            user_lng,
            float(r.lat),
            float(r.lng),
            speed_kmh=settings.eta_speed_kmh,
        )
        if max_eta is not None and eta_min > max_eta:
            continue
        _, hours_warn = parse_open_hours_ist(r.open_hours)
        items.append(
            RestaurantOut(
                id=r.id,
                name=r.name,
                city=r.city,
                cuisine=r.cuisine,
                lat=float(r.lat),
                lng=float(r.lng),
                rating=float(r.rating) if r.rating is not None else None,
                open_hours=r.open_hours,
                is_open=bool(r.is_open),
                price_band=int(r.price_band),
                eta_minutes=eta_min,
                eta_basis=eta_basis,
                hours_warning=hours_warn,
            )
        )

    if sort == "eta":
        items.sort(key=lambda x: (x.eta_minutes or 999, -(x.rating or 0.0), x.id))
    elif sort == "price_band":
        items.sort(key=lambda x: (x.price_band, -(x.rating or 0.0), x.id))
    elif sort == "name":
        items.sort(key=lambda x: (x.name, x.id))
    else:
        items.sort(key=lambda x: (-(x.rating or 0.0), x.eta_minutes or 999, x.id))

    total = len(items)
    return items[offset : offset + limit], total, eta_basis


async def get_restaurant_menu(
    db: AsyncSession,
    restaurant_id: str,
    profile: Profile,
    settings: Settings,
    *,
    query: str | None = None,
) -> MenuResponse:
    """Return restaurant details (no description) and 25 dishes with per-user blocked reasons."""
    r = (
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
            ).where(Restaurant.id == restaurant_id)
        )
    ).first()
    if r is None:
        raise AppError(404, "NOT_FOUND", f"Restaurant '{restaurant_id}' not found.")

    same_city = r.city.lower() == profile.city.lower()
    if same_city:
        user_lat, user_lng = profile.lat, profile.lng
        eta_basis = _eta_basis(profile)
    else:
        _, user_lat, user_lng = await resolve_city_center(db, r.city)
        eta_basis = "city-centre estimate"

    dish_stmt = (
        select(Dish, FoodOntology.canonical_name, FoodOntology.image_slug)
        .join(FoodOntology, FoodOntology.concept_id == Dish.concept_id)
        .where(Dish.restaurant_id == r.id)
        .order_by(Dish.id)
    )
    if query and query.strip():
        dish_stmt = dish_stmt.where(Dish.name.ilike(f"%{query.strip()}%"))

    rows = (await db.execute(dish_stmt)).all()
    dishes_out: list[DishOut] = []
    min_prep = 999
    for d, canonical_name, image_slug in rows:
        min_prep = min(min_prep, d.prep_minutes)
        eta = calculate_eta_minutes(
            d.prep_minutes,
            user_lat,
            user_lng,
            float(r.lat),
            float(r.lng),
            speed_kmh=settings.eta_speed_kmh,
        )
        reasons = blocked_reasons(
            diet=profile.diet,
            profile_allergens=profile.allergens,
            dish_veg_type=d.veg_type,
            dish_jain_friendly=d.jain_friendly,
            dish_allergens=d.allergens,
            restaurant_is_open=r.is_open,
            dish_is_available=d.is_available,
        )
        dishes_out.append(
            DishOut(
                id=d.id,
                restaurant_id=r.id,
                restaurant_name=r.name,
                concept_id=d.concept_id,
                name=d.name,
                variant_label=d.variant_label,
                veg_type=d.veg_type,
                jain_friendly=d.jain_friendly,
                spice_level=d.spice_level,
                allergens=list(d.allergens),
                price=d.price,
                prep_minutes=d.prep_minutes,
                rating=float(d.rating) if d.rating is not None else None,
                is_available=d.is_available,
                image_url=f"/images/web/{image_slug}.webp",
                image_alt=f"Illustrative photo of {canonical_name}",
                eta_minutes=eta,
                allowed=(len(reasons) == 0),
                blocked_reasons=reasons,
            )
        )

    rest_eta = calculate_eta_minutes(
        min_prep if min_prep < 999 else 15,
        user_lat,
        user_lng,
        float(r.lat),
        float(r.lng),
        speed_kmh=settings.eta_speed_kmh,
    )
    _, hours_warn = parse_open_hours_ist(r.open_hours)
    rest_out = RestaurantOut(
        id=r.id,
        name=r.name,
        city=r.city,
        cuisine=r.cuisine,
        lat=float(r.lat),
        lng=float(r.lng),
        rating=float(r.rating) if r.rating is not None else None,
        open_hours=r.open_hours,
        is_open=bool(r.is_open),
        price_band=int(r.price_band),
        eta_minutes=rest_eta,
        eta_basis=eta_basis,
        hours_warning=hours_warn,
    )
    return MenuResponse(
        restaurant=rest_out,
        eta_basis=eta_basis,
        hours_warning=hours_warn,
        dishes=dishes_out,
    )


async def search_dishes(
    db: AsyncSession,
    profile: Profile,
    settings: Settings,
    *,
    q: str | None = None,
    city: str | None = None,
    cuisine: str | None = None,
    diet: str | None = None,
    exclude_allergens: list[str] | None = None,
    max_price: int | None = None,
    min_rating: float | None = None,
    max_eta: int | None = None,
    min_spice: int | None = None,
    max_spice: int | None = None,
    open_only: bool = True,
    sort: str = "relevance",
    limit: int = 20,
) -> SearchResponse:
    """Execute layered concept search + SQL hard constraints + match-first ranking."""
    if city:
        target_city, ref_lat, ref_lng = await resolve_city_center(db, city)
        same_city = target_city.lower() == profile.city.lower()
        user_lat = profile.lat if same_city else ref_lat
        user_lng = profile.lng if same_city else ref_lng
        eta_basis = _eta_basis(profile) if same_city else "city-centre estimate"
    else:
        target_city = profile.city
        user_lat, user_lng = profile.lat, profile.lng
        eta_basis = _eta_basis(profile)

    eff_diet = _effective_diet(profile.diet, diet)
    extra_alg = [a for a in (exclude_allergens or []) if a in ALLERGENS]
    allowed_veg, require_jain, excluded_alg = sql_eligibility_params(
        diet=eff_diet,
        profile_allergens=profile.allergens,
        extra_exclude_allergens=extra_alg,
    )

    concept_ids: list[str] = []
    matched_by: dict[str, list[str]] = {}
    match_strength: dict[str, float] = {}
    if q and q.strip():
        concept_ids, matched_by, match_strength = await match_concepts(db, q)
        if not concept_ids:
            return SearchResponse(
                results=[],
                total=0,
                eta_basis=eta_basis,
                concepts_matched=[],
                empty_reason=f"No dishes in our catalogue matched '{q.strip()}'.",
                relaxable_soft_filters=[],
            )

    stmt = (
        select(
            Dish.id,
            Dish.restaurant_id,
            Restaurant.name.label("restaurant_name"),
            Restaurant.lat.label("rest_lat"),
            Restaurant.lng.label("rest_lng"),
            Dish.concept_id,
            FoodOntology.canonical_name,
            FoodOntology.image_slug,
            Dish.name,
            Dish.variant_label,
            Dish.veg_type,
            Dish.jain_friendly,
            Dish.spice_level,
            Dish.allergens,
            Dish.price,
            Dish.prep_minutes,
            Dish.rating,
            Dish.is_available,
        )
        .join(Restaurant, Restaurant.id == Dish.restaurant_id)
        .join(FoodOntology, FoodOntology.concept_id == Dish.concept_id)
        .where(
            func.lower(Restaurant.city) == target_city.lower(),
            Dish.is_available.is_(True),
            Dish.veg_type.in_(allowed_veg),
        )
    )

    if open_only:
        stmt = stmt.where(Restaurant.is_open.is_(True))
    if require_jain:
        stmt = stmt.where(Dish.jain_friendly.is_(True))
    if excluded_alg:
        stmt = stmt.where(~Dish.allergens.overlap(excluded_alg))
    if concept_ids:
        stmt = stmt.where(Dish.concept_id.in_(concept_ids))
    if cuisine:
        stmt = stmt.where(func.lower(Restaurant.cuisine) == cuisine.strip().lower())
    if max_price is not None:
        stmt = stmt.where(Dish.price <= max_price)
    if min_rating is not None:
        stmt = stmt.where(Dish.rating >= min_rating)
    if min_spice is not None:
        stmt = stmt.where(Dish.spice_level >= min_spice)
    if max_spice is not None:
        stmt = stmt.where(Dish.spice_level <= max_spice)

    rows = (await db.execute(stmt)).all()
    candidates: list[tuple[tuple, DishOut]] = []
    concept_order = {cid: idx for idx, cid in enumerate(concept_ids)}

    for row in rows:
        eta = calculate_eta_minutes(
            int(row.prep_minutes),
            user_lat,
            user_lng,
            float(row.rest_lat),
            float(row.rest_lng),
            speed_kmh=settings.eta_speed_kmh,
        )
        if max_eta is not None and eta > max_eta:
            continue

        cid = str(row.concept_id)
        channels = matched_by.get(cid, [])
        exact_flag = 1 if ("exact" in channels or "alias" in channels) else 0
        strength = match_strength.get(cid, 0.0)
        rating_val = float(row.rating) if row.rating is not None else 0.0

        if sort == "price":
            sort_key = (row.price, eta, -rating_val, row.id)
        elif sort == "eta":
            sort_key = (eta, -rating_val, row.price, row.id)
        elif sort == "rating":
            sort_key = (-rating_val, eta, row.price, row.id)
        else:
            # F1: match quality / exactness first, then concept order, rating, ETA, price.
            sort_key = (
                -exact_flag,
                -round(strength, 4),
                concept_order.get(cid, 999),
                -rating_val,
                eta,
                row.price,
                row.id,
            )

        candidates.append(
            (
                sort_key,
                DishOut(
                    id=row.id,
                    restaurant_id=row.restaurant_id,
                    restaurant_name=row.restaurant_name,
                    concept_id=cid,
                    name=row.name,
                    variant_label=row.variant_label,
                    veg_type=row.veg_type,
                    jain_friendly=row.jain_friendly,
                    spice_level=row.spice_level,
                    allergens=list(row.allergens),
                    price=row.price,
                    prep_minutes=row.prep_minutes,
                    rating=float(row.rating) if row.rating is not None else None,
                    is_available=row.is_available,
                    image_url=f"/images/web/{row.image_slug}.webp",
                    image_alt=f"Illustrative photo of {row.canonical_name}",
                    eta_minutes=eta,
                    allowed=True,
                    blocked_reasons=[],
                    matched_by=channels,
                ),
            )
        )

    candidates.sort(key=lambda pair: pair[0])

    # Collapse size variants per (restaurant_id, concept_id) for discovery diversity.
    seen_pairs: set[tuple[str, str]] = set()
    results: list[DishOut] = []
    for _, dish in candidates:
        key = (dish.restaurant_id, dish.concept_id)
        if key in seen_pairs:
            continue
        seen_pairs.add(key)
        results.append(dish)
        if len(results) >= limit:
            break

    empty_reason: str | None = None
    relaxable: list[str] = []
    if not results:
        empty_reason = (
            f"No dishes in {target_city} matched all your restrictions and filters."
        )
        if cuisine:
            relaxable.append("cuisine")
        if min_rating is not None:
            relaxable.append("min_rating")
        if min_spice is not None or max_spice is not None:
            relaxable.append("spice_level")

    return SearchResponse(
        results=results,
        total=len(results),
        eta_basis=eta_basis,
        concepts_matched=concept_ids,
        empty_reason=empty_reason,
        relaxable_soft_filters=relaxable,
    )
