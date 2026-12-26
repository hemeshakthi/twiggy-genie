"""Layered concept retrieval (RRF k=60), SQL hard filtering, ranking, diversity, and fallback."""

from __future__ import annotations

import math
from typing import Iterable

from sqlalchemy import func, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.core.errors import AppError
from app.intelligence.intent_parser import (
    extract_food_phrase,
    parse_intent_deterministic,
    semantic_concept_candidates,
)
from app.intelligence.ranking import (
    collapse_variants_and_diversify,
    score_dish_candidate,
)
from app.intelligence.restriction_guard import run_restriction_guard
from app.models.catalogue import Dish, FoodOntology, Restaurant
from app.models.users import Profile
from app.schemas.catalogue import DishOut, MenuResponse, RestaurantOut, SearchResponse
from app.services.eta import calculate_eta_minutes, resolve_city_center
from app.services.ontology_service import get_ontology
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
    """Allow tightening diet only; query parameters never relax profile diet."""
    if not requested_diet or requested_diet not in _DIET_STRICTNESS:
        return profile_diet
    if profile_diet == "jain":
        return "jain"
    if _DIET_STRICTNESS[requested_diet] > _DIET_STRICTNESS[profile_diet]:
        return requested_diet
    return profile_diet


def _concept_char_trigrams(s: str) -> set[str]:
    padded = f"  {s.lower()}  "
    return {padded[i : i + 3] for i in range(max(0, len(padded) - 2))}


def _lexical_embedding_channel(query: str, *, top_k: int = 8) -> list[tuple[str, float]]:
    """Lightweight deterministic char-trigram vector cosine similarity (for Run E comparison)."""
    q_vec = _concept_char_trigrams(query)
    if not q_vec:
        return []
    scored: list[tuple[str, float]] = []
    for cid, entry in get_ontology().items():
        doc = " ".join([entry.canonical_name, *entry.all_search_aliases, *entry.curator_tags])
        d_vec = _concept_char_trigrams(doc)
        if not d_vec:
            continue
        sim = len(q_vec & d_vec) / math.sqrt(len(q_vec) * len(d_vec))
        if sim >= 0.22:
            scored.append((cid, sim))
    scored.sort(key=lambda x: (-x[1], x[0]))
    return scored[:top_k]


async def match_concepts(
    db: AsyncSession,
    raw_query: str,
    *,
    channels: Iterable[str] = ("exact", "alias", "text", "fuzzy"),
    llm_concept_ids: Iterable[str] = (),
    use_char_vectors: bool = False,
    rrf_k: float = 60.0,
) -> tuple[list[str], dict[str, list[str]], dict[str, float]]:
    """Run configured retrieval channels over the 46 concepts and fuse with RRF."""
    q = " ".join(raw_query.strip().lower().split())
    if not q and not llm_concept_ids:
        return [], {}, {}

    sql_channels: dict[str, str] = {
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
            WHERE s >= 0.48
            ORDER BY s DESC, canonical_name
            LIMIT 10
        """,
    }

    rrf_scores: dict[str, float] = {}
    matched_by: dict[str, list[str]] = {}
    best_strength: dict[str, float] = {}

    if q:
        for channel in channels:
            sql = sql_channels.get(channel)
            if sql is None:
                continue
            rows = (await db.execute(text(sql), {"q": q})).mappings().all()
            for rank, row in enumerate(rows, start=1):
                cid = str(row["concept_id"])
                rrf_scores[cid] = rrf_scores.get(cid, 0.0) + 1.0 / (rrf_k + rank)
                matched_by.setdefault(cid, []).append(channel)
                best_strength[cid] = max(best_strength.get(cid, 0.0), float(row["strength"]))

    valid_cids = set(get_ontology().keys())
    for rank, cid in enumerate(llm_concept_ids, start=1):
        if cid in valid_cids:
            rrf_scores[cid] = rrf_scores.get(cid, 0.0) + 1.0 / (rrf_k + rank)
            matched_by.setdefault(cid, []).append("llm_concept")
            best_strength[cid] = max(best_strength.get(cid, 0.0), 1.2)

    if use_char_vectors and q:
        for rank, (cid, sim) in enumerate(_lexical_embedding_channel(q), start=1):
            rrf_scores[cid] = rrf_scores.get(cid, 0.0) + 1.0 / (rrf_k + rank)
            matched_by.setdefault(cid, []).append("char_vector")
            best_strength[cid] = max(best_strength.get(cid, 0.0), float(sim))

    has_strong_hit = any(
        "exact" in chs or "alias" in chs
        for chs in matched_by.values()
    )
    if has_strong_hit:
        # Preserve exact/alias/text/LLM/vector matches and drop unrelated fuzzy-only false positives
        candidate_cids = [
            cid
            for cid, chs in matched_by.items()
            if any(ch != "fuzzy" for ch in chs)
        ]
    elif rrf_scores:
        top_fuzzy = max(best_strength.values())
        candidate_cids = [
            cid
            for cid, chs in matched_by.items()
            if any(ch != "fuzzy" for ch in chs) or (top_fuzzy - best_strength[cid] <= 0.18)
        ]
    else:
        candidate_cids = []

    ordered = sorted(
        candidate_cids,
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
        non_veg_subq = select(Dish.restaurant_id).where(Dish.veg_type != "veg").distinct()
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
    """Return restaurant details (no description) and dishes with per-user blocked reasons."""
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


async def _fetch_filtered_dishes(
    db: AsyncSession,
    *,
    target_city: str,
    user_lat: float,
    user_lng: float,
    speed_kmh: float,
    allowed_veg: list[str],
    require_jain: bool,
    excluded_alg: list[str],
    concept_ids: list[str] | None,
    cuisine: str | None,
    max_price: int | None,
    min_rating: float | None,
    max_eta: int | None,
    min_spice: int | None,
    max_spice: int | None,
    open_only: bool,
    matched_by: dict[str, list[str]],
    match_strength: dict[str, float],
    soft_preferences: tuple[str, ...],
    meal_period: str | None,
    sort: str,
    limit: int,
) -> list[DishOut]:
    if concept_ids is not None and len(concept_ids) == 0:
        return []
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
    scored: list[tuple[float, int, DishOut]] = []

    for row in rows:
        eta = calculate_eta_minutes(
            int(row.prep_minutes),
            user_lat,
            user_lng,
            float(row.rest_lat),
            float(row.rest_lng),
            speed_kmh=speed_kmh,
        )
        if max_eta is not None and eta > max_eta:
            continue

        cid = str(row.concept_id)
        channels = matched_by.get(cid, [])
        dish = DishOut(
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
        )

        if sort == "price":
            primary_score = -float(dish.price)
        elif sort == "eta":
            primary_score = -float(eta)
        elif sort == "rating":
            primary_score = float(dish.rating or 0.0)
        else:
            primary_score = score_dish_candidate(
                dish,
                matched_by=channels,
                match_strength=match_strength.get(cid, 0.0),
                soft_preferences=soft_preferences,
                meal_period=meal_period,
                max_price=max_price,
            )

        scored.append((primary_score, eta, dish))

    return collapse_variants_and_diversify(scored, limit=limit, max_per_restaurant=2)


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
    llm_concept_ids: Iterable[str] = (),
    soft_preferences: tuple[str, ...] = (),
    meal_period: str | None = None,
) -> SearchResponse:
    """Execute layered concept search + SQL hard constraints + diversity + safe fallback."""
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
    extra_alg = {a for a in (exclude_allergens or []) if a in ALLERGENS}
    warnings: list[str] = []
    eff_cuisine = cuisine
    eff_meal = meal_period
    eff_soft = list(soft_preferences)
    eff_max_price = max_price
    eff_max_eta = max_eta
    eff_min_spice = min_spice
    eff_max_spice = max_spice
    food_phrase = ""

    if q and q.strip():
        guard = run_restriction_guard(q, profile_allergens=profile.allergens)
        det = parse_intent_deterministic(q, guard)
        eff_diet = _effective_diet(eff_diet, guard.diet)
        extra_alg.update(a for a in guard.exclude_allergens if a in ALLERGENS)
        warnings.extend(guard.notes)
        if guard.unsupported_ingredients:
            ings = ", ".join(guard.unsupported_ingredients)
            warnings.append(
                f"Ingredient/nutrition metadata ({ings}) is not provided in the dataset and cannot be verified."
            )
        if guard.max_price is not None:
            eff_max_price = min(eff_max_price, guard.max_price) if eff_max_price is not None else guard.max_price
        if guard.max_eta is not None:
            eff_max_eta = min(eff_max_eta, guard.max_eta) if eff_max_eta is not None else guard.max_eta
        if guard.min_spice is not None:
            eff_min_spice = max(eff_min_spice, guard.min_spice) if eff_min_spice is not None else guard.min_spice
        if guard.max_spice is not None:
            eff_max_spice = min(eff_max_spice, guard.max_spice) if eff_max_spice is not None else guard.max_spice
        if eff_cuisine is None:
            eff_cuisine = det.cuisine
        if eff_meal is None:
            eff_meal = det.meal_period
        for pref in det.soft_preferences:
            if pref not in eff_soft:
                eff_soft.append(pref)
        if guard.clarifying_questions or "clarify" in det.actions:
            clarify_msg = (
                guard.clarifying_questions[0]
                if guard.clarifying_questions
                else "Could you share a dish, cuisine, or budget so I can narrow down options?"
            )
            return SearchResponse(
                results=[],
                total=0,
                eta_basis=eta_basis,
                concepts_matched=[],
                empty_reason=clarify_msg,
                relaxable_soft_filters=[],
                fallback_step="clarification_needed",
                warnings=list(dict.fromkeys(warnings)),
            )
        food_phrase = extract_food_phrase(guard.cleaned_text)
    else:
        det = None

    allowed_veg, require_jain, excluded_alg = sql_eligibility_params(
        diet=eff_diet,
        profile_allergens=profile.allergens,
        extra_exclude_allergens=sorted(extra_alg),
    )

    concept_ids: list[str] = []
    concept_filter: list[str] | None = None
    matched_by: dict[str, list[str]] = {}
    match_strength: dict[str, float] = {}
    if (q and q.strip()) or llm_concept_ids:
        query_for_concepts = food_phrase if (q and q.strip()) else ""
        concept_ids, matched_by, match_strength = await match_concepts(
            db,
            query_for_concepts,
            llm_concept_ids=llm_concept_ids,
        )
        if not concept_ids and det is not None:
            sem_cids = semantic_concept_candidates(det)
            if sem_cids:
                concept_ids = sem_cids
                matched_by = {cid: ["semantic_tag"] for cid in sem_cids}
                match_strength = {cid: 1.0 for cid in sem_cids}

        has_browse_constraint = any(
            [
                eff_cuisine is not None,
                eff_meal is not None,
                bool(eff_soft),
                eff_min_spice is not None,
                eff_max_spice is not None,
                eff_max_price is not None and not query_for_concepts,
                eff_max_eta is not None and not query_for_concepts,
            ]
        )
        if concept_ids:
            concept_filter = concept_ids
        elif has_browse_constraint and (not query_for_concepts or eff_cuisine is not None):
            concept_filter = None
        else:
            return SearchResponse(
                results=[],
                total=0,
                eta_basis=eta_basis,
                concepts_matched=[],
                empty_reason=f"No dishes in our catalogue matched '{(q or '').strip()}'.",
                relaxable_soft_filters=[],
                fallback_step="no_concept_match",
                warnings=list(dict.fromkeys(warnings)),
            )

    results = await _fetch_filtered_dishes(
        db,
        target_city=target_city,
        user_lat=user_lat,
        user_lng=user_lng,
        speed_kmh=settings.eta_speed_kmh,
        allowed_veg=allowed_veg,
        require_jain=require_jain,
        excluded_alg=excluded_alg,
        concept_ids=concept_filter,
        cuisine=eff_cuisine,
        max_price=eff_max_price,
        min_rating=min_rating,
        max_eta=eff_max_eta,
        min_spice=eff_min_spice,
        max_spice=eff_max_spice,
        open_only=open_only,
        matched_by=matched_by,
        match_strength=match_strength,
        soft_preferences=tuple(eff_soft),
        meal_period=eff_meal,
        sort=sort,
        limit=limit,
    )

    empty_reason: str | None = None
    relaxable: list[str] = []
    fallback_step: str | None = None
    alternatives: list[DishOut] = []

    if not results:
        empty_reason = f"No dishes in {target_city} matched all your restrictions and filters."
        if eff_cuisine:
            relaxable.append("cuisine")
        if min_rating is not None:
            relaxable.append("min_rating")
        if eff_min_spice is not None or eff_max_spice is not None:
            relaxable.append("spice_level")

        # Safe fallback: same curator category (never violating diet, allergens, price, or ETA)
        if concept_ids:
            ontology = get_ontology()
            cats = {
                ontology[cid].curator_category
                for cid in concept_ids
                if cid in ontology
            }
            same_cat_cids = [
                cid
                for cid, entry in ontology.items()
                if entry.curator_category in cats and cid not in concept_ids
            ]
            if same_cat_cids:
                alternatives = await _fetch_filtered_dishes(
                    db,
                    target_city=target_city,
                    user_lat=user_lat,
                    user_lng=user_lng,
                    speed_kmh=settings.eta_speed_kmh,
                    allowed_veg=allowed_veg,
                    require_jain=require_jain,
                    excluded_alg=excluded_alg,
                    concept_ids=same_cat_cids,
                    cuisine=None,
                    max_price=eff_max_price,
                    min_rating=None,
                    max_eta=eff_max_eta,
                    min_spice=None,
                    max_spice=None,
                    open_only=True,
                    matched_by={},
                    match_strength={},
                    soft_preferences=tuple(eff_soft),
                    meal_period=eff_meal,
                    sort="relevance",
                    limit=5,
                )
                if alternatives:
                    fallback_step = "same_category_safe_alternatives"

        # If still no alternatives (e.g. Chinese + soy allergy), offer safe open dishes from other cuisines
        if not alternatives:
            alternatives = await _fetch_filtered_dishes(
                db,
                target_city=target_city,
                user_lat=user_lat,
                user_lng=user_lng,
                speed_kmh=settings.eta_speed_kmh,
                allowed_veg=allowed_veg,
                require_jain=require_jain,
                excluded_alg=excluded_alg,
                concept_ids=None,
                cuisine=None,
                max_price=eff_max_price,
                min_rating=None,
                max_eta=eff_max_eta,
                min_spice=None,
                max_spice=None,
                open_only=True,
                matched_by={},
                match_strength={},
                soft_preferences=tuple(eff_soft),
                meal_period=eff_meal,
                sort="rating",
                limit=5,
            )
            if alternatives:
                fallback_step = "safe_other_cuisine_alternatives"

    return SearchResponse(
        results=results,
        total=len(results),
        eta_basis=eta_basis,
        concepts_matched=concept_ids,
        empty_reason=empty_reason,
        relaxable_soft_filters=relaxable,
        fallback_step=fallback_step,
        alternatives=alternatives,
        warnings=list(dict.fromkeys(warnings)),
    )
