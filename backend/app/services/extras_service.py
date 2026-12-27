"""Phase 12 Extras service: favourites, recent searches, saved meal combinations, and persisted notices."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone

from sqlalchemy import delete, desc, select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.config import Settings
from app.core.errors import AppError
from app.models.catalogue import Dish, FoodOntology, Restaurant
from app.models.commerce import Cart, Order, OrderEvent
from app.models.extras import DismissedNotice, RecentSearch, SavedMeal, UserFavourite
from app.models.group_context import Group, GroupParticipant
from app.models.users import Profile, User
from app.schemas.catalogue import DishOut, RestaurantOut
from app.schemas.commerce import CartItemRequest
from app.schemas.extras import (
    CreateSavedMealRequest,
    FavouriteDishOut,
    FavouriteRestaurantOut,
    FavouritesListOut,
    FavouriteToggleRequest,
    LoadSavedMealResponse,
    NoticeOut,
    NoticesListOut,
    RecentSearchOut,
    SavedMealDishStatusOut,
    SavedMealOut,
)
from app.services.cart_service import update_cart_item, view_cart
from app.services.eta import calculate_eta_minutes
from app.services.policy import blocked_reasons, parse_open_hours_ist


def _eta_basis(profile: Profile) -> str:
    return "saved address" if profile.default_address_id else "city-centre estimate"


# ---------------------------------------------------------------------------
# EX1: Favourites
# ---------------------------------------------------------------------------


async def list_favourites(
    db: AsyncSession,
    user: User,
    profile: Profile,
    settings: Settings,
) -> FavouritesListOut:
    """List user's saved dishes & restaurants with live availability, ETA, and diet/allergen revalidation."""
    rows = list(
        (
            await db.execute(
                select(UserFavourite)
                .where(UserFavourite.user_id == user.id)
                .order_by(desc(UserFavourite.created_at))
            )
        )
        .scalars()
        .all()
    )
    dish_ids = [r.target_id for r in rows if r.target_type == "dish"]
    rest_ids = [r.target_id for r in rows if r.target_type == "restaurant"]

    dishes_map: dict[str, Dish] = {}
    if dish_ids:
        for d in (await db.execute(select(Dish).where(Dish.id.in_(dish_ids)))).scalars().all():
            dishes_map[d.id] = d
            rest_ids.append(d.restaurant_id)

    rest_ids_unique = list(dict.fromkeys(rest_ids))
    rests_map: dict[str, Restaurant] = {}
    if rest_ids_unique:
        for r in (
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
                ).where(Restaurant.id.in_(rest_ids_unique))
            )
        ).all():
            rests_map[r.id] = r  # RowMapping / Row with safe columns only (zero description)

    concept_ids = list({d.concept_id for d in dishes_map.values()})
    ont_map: dict[str, FoodOntology] = {}
    if concept_ids:
        for ont in (
            await db.execute(select(FoodOntology).where(FoodOntology.concept_id.in_(concept_ids)))
        ).scalars().all():
            ont_map[ont.concept_id] = ont

    basis = _eta_basis(profile)
    fav_dishes: list[FavouriteDishOut] = []
    fav_restaurants: list[FavouriteRestaurantOut] = []

    for fav in rows:
        if fav.target_type == "dish":
            d = dishes_map.get(fav.target_id)
            if d is None:
                continue
            r = rests_map.get(d.restaurant_id)
            if r is None:
                continue
            reasons = blocked_reasons(
                diet=profile.diet,
                profile_allergens=profile.allergens,
                dish_veg_type=d.veg_type,
                dish_jain_friendly=d.jain_friendly,
                dish_allergens=d.allergens,
                restaurant_is_open=bool(r.is_open),
                dish_is_available=d.is_available,
            )
            if r.city.lower() != profile.city.lower():
                reasons.append(f"CITY_MISMATCH:{r.city}")
            eta = calculate_eta_minutes(
                d.prep_minutes,
                float(profile.lat),
                float(profile.lng),
                float(r.lat),
                float(r.lng),
                speed_kmh=settings.eta_speed_kmh,
            )
            ont = ont_map.get(d.concept_id)
            slug = ont.image_slug if ont else d.concept_id
            fav_dishes.append(
                FavouriteDishOut(
                    favourite_id=fav.id,
                    created_at=fav.created_at,
                    dish=DishOut(
                        id=d.id,
                        restaurant_id=d.restaurant_id,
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
                        rating=d.rating,
                        is_available=d.is_available,
                        image_url=f"/images/web/{slug}.webp",
                        image_alt=f"Illustrative photo of {d.name}",
                        eta_minutes=eta,
                        allowed=len(reasons) == 0,
                        blocked_reasons=reasons,
                        matched_by=["favourite"],
                    ),
                )
            )
        else:
            r = rests_map.get(fav.target_id)
            if r is None:
                continue
            _hours_ok, hours_warning = parse_open_hours_ist(r.open_hours)
            eta = calculate_eta_minutes(
                20,
                float(profile.lat),
                float(profile.lng),
                float(r.lat),
                float(r.lng),
                speed_kmh=settings.eta_speed_kmh,
            )
            fav_restaurants.append(
                FavouriteRestaurantOut(
                    favourite_id=fav.id,
                    created_at=fav.created_at,
                    restaurant=RestaurantOut(
                        id=r.id,
                        name=r.name,
                        city=r.city,
                        cuisine=r.cuisine,
                        lat=float(r.lat),
                        lng=float(r.lng),
                        rating=r.rating,
                        open_hours=r.open_hours,
                        is_open=bool(r.is_open),
                        price_band=r.price_band,
                        eta_minutes=eta,
                        eta_basis=basis,
                        hours_warning=hours_warning,
                    ),
                )
            )

    return FavouritesListOut(dishes=fav_dishes, restaurants=fav_restaurants)


async def add_favourite(
    db: AsyncSession,
    user: User,
    profile: Profile,
    settings: Settings,
    payload: FavouriteToggleRequest,
) -> FavouritesListOut:
    """Validate catalogue target exists and idempotently save favourite."""
    if payload.target_type == "dish":
        exists = (
            await db.execute(select(Dish.id).where(Dish.id == payload.target_id))
        ).scalar_one_or_none()
        if exists is None:
            raise AppError(404, "DISH_NOT_FOUND", "Dish not found.")
    else:
        exists = (
            await db.execute(select(Restaurant.id).where(Restaurant.id == payload.target_id))
        ).scalar_one_or_none()
        if exists is None:
            raise AppError(404, "RESTAURANT_NOT_FOUND", "Restaurant not found.")

    await db.execute(
        pg_insert(UserFavourite)
        .values(
            id=uuid.uuid4(),
            user_id=user.id,
            target_type=payload.target_type,
            target_id=payload.target_id,
        )
        .on_conflict_do_nothing(index_elements=["user_id", "target_type", "target_id"])
    )
    await db.commit()
    return await list_favourites(db, user, profile, settings)


async def remove_favourite(
    db: AsyncSession,
    user: User,
    target_type: str,
    target_id: str,
) -> dict[str, bool]:
    res = await db.execute(
        delete(UserFavourite).where(
            UserFavourite.user_id == user.id,
            UserFavourite.target_type == target_type,
            UserFavourite.target_id == target_id,
        )
    )
    if (res.rowcount or 0) == 0:
        raise AppError(404, "FAVOURITE_NOT_FOUND", "Favourite entry not found.")
    await db.commit()
    return {"ok": True}


async def clear_favourites(db: AsyncSession, user: User) -> dict[str, bool]:
    await db.execute(delete(UserFavourite).where(UserFavourite.user_id == user.id))
    await db.commit()
    return {"ok": True}


# ---------------------------------------------------------------------------
# EX1: Recent Searches
# ---------------------------------------------------------------------------


async def record_recent_search(
    db: AsyncSession,
    user: User,
    query_text: str,
    city: str | None = None,
) -> None:
    """Single-statement upsert recording recent search for web/personal users (no N+1 overhead)."""
    cleaned = " ".join(query_text.strip().split())
    if not cleaned or len(cleaned) < 2:
        return
    cleaned = cleaned[:120]
    norm = cleaned.lower()
    now = datetime.now(timezone.utc)
    await db.execute(
        pg_insert(RecentSearch)
        .values(
            id=uuid.uuid4(),
            user_id=user.id,
            query_text=cleaned,
            normalized_query=norm,
            city=city,
            searched_at=now,
        )
        .on_conflict_do_update(
            index_elements=["user_id", "normalized_query"],
            set_={"query_text": cleaned, "city": city, "searched_at": now},
        )
    )
    await db.commit()


async def list_recent_searches(db: AsyncSession, user: User, *, limit: int = 10) -> list[RecentSearchOut]:
    rows = (
        (
            await db.execute(
                select(RecentSearch)
                .where(RecentSearch.user_id == user.id)
                .order_by(desc(RecentSearch.searched_at))
                .limit(limit)
            )
        )
        .scalars()
        .all()
    )
    return [
        RecentSearchOut(id=r.id, query_text=r.query_text, city=r.city, searched_at=r.searched_at)
        for r in rows
    ]


async def delete_recent_search(db: AsyncSession, user: User, search_id: uuid.UUID) -> dict[str, bool]:
    res = await db.execute(
        delete(RecentSearch).where(RecentSearch.id == search_id, RecentSearch.user_id == user.id)
    )
    if (res.rowcount or 0) == 0:
        raise AppError(404, "RECENT_SEARCH_NOT_FOUND", "Recent search not found.")
    await db.commit()
    return {"ok": True}


async def clear_recent_searches(db: AsyncSession, user: User) -> dict[str, bool]:
    await db.execute(delete(RecentSearch).where(RecentSearch.user_id == user.id))
    await db.commit()
    return {"ok": True}


# ---------------------------------------------------------------------------
# EX2: Saved Meal Combinations (actual dish IDs, strictly revalidated)
# ---------------------------------------------------------------------------


async def list_saved_meals(
    db: AsyncSession,
    user: User,
    profile: Profile,
) -> list[SavedMealOut]:
    """Return user's saved meal combos with live DB price, availability, and policy revalidation."""
    rows = list(
        (
            await db.execute(
                select(SavedMeal)
                .where(SavedMeal.user_id == user.id)
                .order_by(desc(SavedMeal.updated_at))
            )
        )
        .scalars()
        .all()
    )
    if not rows:
        return []

    rest_ids = list({r.restaurant_id for r in rows})
    dish_ids = list({it["dish_id"] for r in rows for it in r.items_json})

    rests = {
        r.id: r
        for r in (
            await db.execute(
                select(Restaurant.id, Restaurant.name, Restaurant.city, Restaurant.is_open).where(
                    Restaurant.id.in_(rest_ids)
                )
            )
        ).all()
    }
    dishes = {
        d.id: d
        for d in (
            await db.execute(select(Dish).where(Dish.id.in_(dish_ids)))
        )
        .scalars()
        .all()
    } if dish_ids else {}
    ont_ids = list({d.concept_id for d in dishes.values()})
    onts = {
        o.concept_id: o
        for o in (
            await db.execute(select(FoodOntology).where(FoodOntology.concept_id.in_(ont_ids)))
        )
        .scalars()
        .all()
    } if ont_ids else {}

    out: list[SavedMealOut] = []
    for meal in rows:
        rest = rests.get(meal.restaurant_id)
        item_statuses: list[SavedMealDishStatusOut] = []
        eligible_all = bool(rest is not None and rest.is_open)
        blocked_msgs: list[str] = []
        total_current = 0

        if rest is None:
            eligible_all = False
            blocked_msgs.append("Restaurant no longer exists.")
        elif not rest.is_open:
            blocked_msgs.append(f"{rest.name} is currently closed.")

        for line in meal.items_json:
            did = line["dish_id"]
            qty = int(line.get("quantity", 1))
            dish = dishes.get(did)
            if dish is None or rest is None:
                eligible_all = False
                blocked_msgs.append(f"Dish {did} is unavailable.")
                item_statuses.append(
                    SavedMealDishStatusOut(
                        dish_id=did,
                        dish_name=did,
                        quantity=qty,
                        current_unit_price=None,
                        eligible=False,
                        blocked_reasons=["DISH_UNAVAILABLE"],
                        image_url="/images/web/masala-dosa.webp",
                        image_alt=f"Illustrative photo of {did}",
                    )
                )
                continue

            reasons = blocked_reasons(
                diet=profile.diet,
                profile_allergens=profile.allergens,
                dish_veg_type=dish.veg_type,
                dish_jain_friendly=dish.jain_friendly,
                dish_allergens=dish.allergens,
                restaurant_is_open=bool(rest.is_open),
                dish_is_available=dish.is_available,
            )
            if rest.city.lower() != profile.city.lower():
                reasons.append(f"CITY_MISMATCH:{rest.city}")
            eligible = len(reasons) == 0
            if not eligible:
                eligible_all = False
                blocked_msgs.append(f"{dish.name}: {', '.join(reasons)}")

            total_current += dish.price * qty
            ont = onts.get(dish.concept_id)
            slug = ont.image_slug if ont else dish.concept_id
            item_statuses.append(
                SavedMealDishStatusOut(
                    dish_id=did,
                    dish_name=dish.name,
                    quantity=qty,
                    current_unit_price=dish.price,
                    eligible=eligible,
                    blocked_reasons=reasons,
                    image_url=f"/images/web/{slug}.webp",
                    image_alt=f"Illustrative photo of {dish.name}",
                )
            )

        out.append(
            SavedMealOut(
                id=meal.id,
                name=meal.name,
                restaurant_id=meal.restaurant_id,
                restaurant_name=rest.name if rest else meal.restaurant_id,
                restaurant_is_open=bool(rest.is_open) if rest else False,
                items=item_statuses,
                eligible_all=eligible_all,
                blocked_summary=" ".join(dict.fromkeys(blocked_msgs)) if blocked_msgs else None,
                total_current_price=total_current,
                updated_at=meal.updated_at,
            )
        )
    return out


async def create_saved_meal(
    db: AsyncSession,
    user: User,
    profile: Profile,
    payload: CreateSavedMealRequest,
) -> SavedMealOut:
    """Create a saved meal from explicit dish IDs or user's active cart (enforcing 1 restaurant)."""
    raw_items: list[tuple[str, int]] = []
    if payload.from_cart or not payload.items:
        cart = (
            await db.execute(
                select(Cart).options(selectinload(Cart.items)).where(Cart.user_id == user.id)
            )
        ).scalar_one_or_none()
        if cart is None or not cart.items:
            raise AppError(422, "CART_EMPTY", "Your active cart is empty; add dishes before saving a meal.")
        raw_items = [(ci.dish_id, ci.quantity) for ci in cart.items]
    else:
        merged: dict[str, int] = {}
        for it in payload.items:
            merged[it.dish_id] = min(50, merged.get(it.dish_id, 0) + it.quantity)
        raw_items = list(merged.items())

    dish_ids = [did for did, _ in raw_items]
    dishes = {
        d.id: d
        for d in (await db.execute(select(Dish).where(Dish.id.in_(dish_ids)))).scalars().all()
    }
    missing = [did for did in dish_ids if did not in dishes]
    if missing:
        raise AppError(404, "DISH_NOT_FOUND", f"Unknown dish ID(s): {', '.join(missing)}.")

    rest_ids = {dishes[did].restaurant_id for did in dish_ids}
    if len(rest_ids) != 1:
        raise AppError(
            422,
            "MULTIPLE_RESTAURANTS",
            "All dishes in a saved meal combination must belong to the same restaurant.",
        )
    rest_id = next(iter(rest_ids))

    existing_name = (
        await db.execute(
            select(SavedMeal).where(SavedMeal.user_id == user.id, SavedMeal.name == payload.name)
        )
    ).scalar_one_or_none()
    if existing_name is not None:
        raise AppError(409, "SAVED_MEAL_EXISTS", f"A saved meal named '{payload.name}' already exists.")

    meal = SavedMeal(
        id=uuid.uuid4(),
        user_id=user.id,
        name=payload.name,
        restaurant_id=rest_id,
        items_json=[{"dish_id": did, "quantity": qty} for did, qty in raw_items],
    )
    db.add(meal)
    await db.commit()
    meals = await list_saved_meals(db, user, profile)
    return next(m for m in meals if m.id == meal.id)


async def delete_saved_meal(db: AsyncSession, user: User, meal_id: uuid.UUID) -> dict[str, bool]:
    res = await db.execute(
        delete(SavedMeal).where(SavedMeal.id == meal_id, SavedMeal.user_id == user.id)
    )
    if (res.rowcount or 0) == 0:
        raise AppError(404, "SAVED_MEAL_NOT_FOUND", "Saved meal not found.")
    await db.commit()
    return {"ok": True}


async def load_saved_meal_into_cart(
    db: AsyncSession,
    user: User,
    profile: Profile,
    settings: Settings,
    meal_id: uuid.UUID,
    *,
    replace: bool = False,
) -> LoadSavedMealResponse:
    """Revalidate every saved-meal line against current policy/open/price before updating cart."""
    meals = await list_saved_meals(db, user, profile)
    meal = next((m for m in meals if m.id == meal_id), None)
    if meal is None:
        raise AppError(404, "SAVED_MEAL_NOT_FOUND", "Saved meal not found.")

    if not meal.restaurant_is_open:
        raise AppError(
            422,
            "RESTAURANT_CLOSED",
            f"{meal.restaurant_name} is currently closed and cannot accept this saved meal.",
        )

    eligible_lines = [it for it in meal.items if it.eligible]
    skipped = [
        {"dish_id": it.dish_id, "dish_name": it.dish_name, "blocked_reasons": it.blocked_reasons}
        for it in meal.items
        if not it.eligible
    ]
    if not eligible_lines:
        raise AppError(
            422,
            "POLICY_BLOCKED",
            meal.blocked_summary or "All dishes in this saved meal are blocked under your current profile.",
            details={"skipped_items": skipped},
        )

    warnings: list[str] = []
    if skipped:
        warnings.append(f"Skipped {len(skipped)} item(s) blocked under your current dietary/availability rules.")

    first = True
    for line in eligible_lines:
        await update_cart_item(
            db,
            user,
            profile,
            settings,
            CartItemRequest(
                dish_id=line.dish_id,
                quantity=line.quantity,
                mode="add",
                replace=replace and first,
            ),
        )
        first = False

    cart = await view_cart(db, user, profile, settings)
    return LoadSavedMealResponse(cart=cart, skipped_items=skipped, warnings=warnings)


# ---------------------------------------------------------------------------
# EX5: In-App Activity Notices (derived strictly from persisted events)
# ---------------------------------------------------------------------------


async def list_notices(
    db: AsyncSession,
    user: User,
    *,
    include_dismissed: bool = False,
) -> NoticesListOut:
    """Build real activity notices from user's persisted OrderEvent and Group rows."""
    dismissed_rows = set(
        (
            await db.execute(
                select(DismissedNotice.notice_key).where(DismissedNotice.user_id == user.id)
            )
        )
        .scalars()
        .all()
    )

    notices: list[NoticeOut] = []

    orders = (
        (
            await db.execute(
                select(Order)
                .options(selectinload(Order.events))
                .where(Order.user_id == user.id)
                .order_by(desc(Order.placed_at))
                .limit(15)
            )
        )
        .scalars()
        .all()
    )
    for ord_row in orders:
        if ord_row.awaiting_app_approval and ord_row.status == "PLACED":
            key = f"order-approval:{ord_row.id}"
            is_dis = key in dismissed_rows
            if include_dismissed or not is_dis:
                notices.append(
                    NoticeOut(
                        notice_key=key,
                        kind="order",
                        title=f"Action needed: Approve {ord_row.order_number}",
                        body=f"Order at {ord_row.restaurant_name} is awaiting your in-app approval before kitchen progress starts.",
                        link_path=f"/orders/{ord_row.id}",
                        occurred_at=ord_row.placed_at,
                        dismissed=is_dis,
                    )
                )

        if ord_row.events:
            latest_ev: OrderEvent = max(ord_row.events, key=lambda e: e.occurred_at)
            key = f"order-ev:{ord_row.id}:{latest_ev.status}"
            is_dis = key in dismissed_rows
            if include_dismissed or not is_dis:
                notices.append(
                    NoticeOut(
                        notice_key=key,
                        kind="order",
                        title=f"Order {ord_row.order_number}: {latest_ev.status.replace('_', ' ')}",
                        body=f"{ord_row.restaurant_name} — {latest_ev.note}",
                        link_path=f"/orders/{ord_row.id}",
                        occurred_at=latest_ev.occurred_at,
                        dismissed=is_dis,
                    )
                )

    groups = (
        (
            await db.execute(
                select(Group)
                .join(GroupParticipant, GroupParticipant.group_id == Group.id)
                .where(
                    GroupParticipant.user_id == user.id,
                    GroupParticipant.status == "ACTIVE",
                )
                .order_by(desc(Group.updated_at))
                .limit(10)
            )
        )
        .scalars()
        .all()
    )
    for grp in groups:
        key = f"group:{grp.id}:{grp.status}"
        is_dis = key in dismissed_rows
        if include_dismissed or not is_dis:
            notices.append(
                NoticeOut(
                    notice_key=key,
                    kind="group",
                    title=f"Group '{grp.title}' is {grp.status}",
                    body=(
                        "Your group order was placed."
                        if grp.status == "PLACED"
                        else f"Session status is {grp.status}."
                    ),
                    link_path=f"/orders/{grp.placed_order_id}"
                    if grp.status == "PLACED" and grp.placed_order_id
                    else f"/groups/{grp.id}",
                    occurred_at=grp.updated_at,
                    dismissed=is_dis,
                )
            )

    notices.sort(key=lambda n: n.occurred_at, reverse=True)
    unread = sum(1 for n in notices if not n.dismissed)
    return NoticesListOut(notices=notices, unread_count=unread)


async def dismiss_notice(db: AsyncSession, user: User, notice_key: str) -> dict[str, bool]:
    if not notice_key or len(notice_key) > 128:
        raise AppError(422, "INVALID_NOTICE", "Invalid notice key.")
    await db.execute(
        pg_insert(DismissedNotice)
        .values(id=uuid.uuid4(), user_id=user.id, notice_key=notice_key)
        .on_conflict_do_nothing(index_elements=["user_id", "notice_key"])
    )
    await db.commit()
    return {"ok": True}
