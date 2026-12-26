"""Shared row-locked cart CRUD, policy revalidation, and confirmation revocation."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Sequence

from sqlalchemy import delete, select, update
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.core.errors import AppError
from app.models.catalogue import Dish, FoodOntology, Restaurant
from app.models.commerce import Cart, CartItem, Confirmation
from app.models.users import Address, Profile, User
from app.schemas.commerce import (
    CartItemOut,
    CartItemRequest,
    CartOut,
    CartRestaurantOut,
)
from app.services.eta import calculate_eta_minutes, resolve_city_center
from app.services.policy import ALLERGENS, blocked_reasons, parse_open_hours_ist
from app.services.pricing import compute_cart_totals, compute_line_total

_DIET_STRICTNESS = {"nonveg": 0, "eggetarian": 1, "veg": 2, "jain": 3}


def stricter_diet(a: str, b: str | None) -> str:
    """Return the stricter dietary tier so profile diet is never loosened."""
    if not b or b not in _DIET_STRICTNESS:
        return a
    if _DIET_STRICTNESS[b] > _DIET_STRICTNESS.get(a, 0):
        return b
    return a


def _primary_policy_error_code(reasons: Sequence[str]) -> str:
    for r in reasons:
        if r == "RESTAURANT_CLOSED":
            return "RESTAURANT_CLOSED"
        if r == "DISH_UNAVAILABLE":
            return "DISH_UNAVAILABLE"
        if r == "DIET_BLOCKED":
            return "DIET_BLOCKED"
        if r.startswith("ALLERGEN_BLOCKED:"):
            return "ALLERGEN_BLOCKED"
    return "DIET_BLOCKED"


async def resolve_delivery_coordinates(
    db: AsyncSession,
    profile: Profile,
    restaurant_city: str,
) -> tuple[dict, float, float, str]:
    """Resolve delivery address snapshot, coordinates, and honest ETA basis."""
    same_city = profile.city.lower() == restaurant_city.lower()
    if same_city and profile.default_address_id:
        addr = (
            await db.execute(
                select(Address).where(
                    Address.id == profile.default_address_id,
                    Address.user_id == profile.user_id,
                )
            )
        ).scalar_one_or_none()
        if addr is not None and addr.city.lower() == restaurant_city.lower():
            basis = "saved address"
            return (
                {
                    "id": str(addr.id),
                    "label": addr.label,
                    "address_text": addr.address_text,
                    "city": addr.city,
                    "lat": float(addr.lat),
                    "lng": float(addr.lng),
                    "eta_basis": basis,
                },
                float(addr.lat),
                float(addr.lng),
                basis,
            )

    if same_city and not profile.default_address_id:
        basis = "city-centre estimate"
        return (
            {
                "id": "",
                "label": "City centre",
                "address_text": f"{profile.city} city centre",
                "city": profile.city,
                "lat": float(profile.lat),
                "lng": float(profile.lng),
                "eta_basis": basis,
            },
            float(profile.lat),
            float(profile.lng),
            basis,
        )

    canonical_city, ref_lat, ref_lng = await resolve_city_center(db, restaurant_city)
    basis = "city-centre estimate"
    return (
        {
            "id": "",
            "label": "City centre",
            "address_text": f"{canonical_city} city centre",
            "city": canonical_city,
            "lat": float(ref_lat),
            "lng": float(ref_lng),
            "eta_basis": basis,
        },
        float(ref_lat),
        float(ref_lng),
        basis,
    )


async def get_or_lock_cart(db: AsyncSession, user_id: uuid.UUID) -> Cart:
    """Ensure the user's Cart row exists and lock it FOR UPDATE for serialized mutations."""
    await db.execute(
        pg_insert(Cart)
        .values(user_id=user_id, version=1, order_exclude_allergens=[])
        .on_conflict_do_nothing(index_elements=["user_id"])
    )
    cart = (
        await db.execute(
            select(Cart).where(Cart.user_id == user_id).with_for_update()
        )
    ).scalar_one()
    return cart


async def revoke_active_confirmations(
    db: AsyncSession,
    user_id: uuid.UUID,
    *,
    reason: str = "state_changed",
) -> bool:
    """Revoke all unconsumed active preview confirmations for this user."""
    res = await db.execute(
        update(Confirmation)
        .where(
            Confirmation.user_id == user_id,
            Confirmation.used_at.is_(None),
            Confirmation.revoked_at.is_(None),
        )
        .values(revoked_at=datetime.now(timezone.utc), revoke_reason=reason)
    )
    return (res.rowcount or 0) > 0


async def _load_cart_rows(db: AsyncSession, cart_id: uuid.UUID):
    return (
        await db.execute(
            select(CartItem, Dish, Restaurant, FoodOntology)
            .join(Dish, Dish.id == CartItem.dish_id)
            .join(Restaurant, Restaurant.id == Dish.restaurant_id)
            .join(FoodOntology, FoodOntology.concept_id == Dish.concept_id)
            .where(CartItem.cart_id == cart_id)
            .order_by(CartItem.dish_id)
        )
    ).all()


async def build_cart_out(
    db: AsyncSession,
    profile: Profile,
    settings: Settings,
    cart: Cart,
) -> CartOut:
    """Revalidate all items in a Cart against current DB prices, availability, and policy."""
    rows = await _load_cart_rows(db, cart.id)
    if not rows:
        return CartOut(
            cart_id=cart.id,
            restaurant=None,
            version=cart.version,
            items=[],
            subtotal=0,
            total=0,
            item_count=0,
            budget=profile.budget,
            over_budget=False,
            order_exclude_allergens=list(cart.order_exclude_allergens),
            order_diet_override=cart.order_diet_override,
            warnings=[],
        )

    eff_diet = stricter_diet(profile.diet, cart.order_diet_override)
    order_excl = [a for a in cart.order_exclude_allergens if a in ALLERGENS]
    first_rest: Restaurant = rows[0][2]
    _, ref_lat, ref_lng, eta_basis = await resolve_delivery_coordinates(db, profile, first_rest.city)
    max_prep = max(int(r[1].prep_minutes) for r in rows)
    eta_min = calculate_eta_minutes(
        max_prep,
        ref_lat,
        ref_lng,
        float(first_rest.lat),
        float(first_rest.lng),
        speed_kmh=settings.eta_speed_kmh,
    )
    _, hours_warn = parse_open_hours_ist(first_rest.open_hours)

    warnings: list[str] = []
    if hours_warn:
        warnings.append(hours_warn)
    if not first_rest.is_open:
        warnings.append(f"{first_rest.name} is currently closed and cannot accept orders.")

    items_out: list[CartItemOut] = []
    blocked_any = False
    for ci, dish, rest, ont in rows:
        reasons = blocked_reasons(
            diet=eff_diet,
            profile_allergens=profile.allergens,
            dish_veg_type=dish.veg_type,
            dish_jain_friendly=dish.jain_friendly,
            dish_allergens=dish.allergens,
            restaurant_is_open=rest.is_open,
            dish_is_available=dish.is_available,
            extra_exclude_allergens=order_excl,
        )
        eligible = len(reasons) == 0
        if not eligible:
            blocked_any = True
        items_out.append(
            CartItemOut(
                dish_id=dish.id,
                name=dish.name,
                variant_label=dish.variant_label,
                concept_id=dish.concept_id,
                unit_price=dish.price,
                quantity=ci.quantity,
                line_total=compute_line_total(dish.price, ci.quantity),
                veg_type=dish.veg_type,
                jain_friendly=dish.jain_friendly,
                allergens=list(dish.allergens),
                is_available=dish.is_available,
                image_url=f"/images/web/{ont.image_slug}.webp",
                image_alt=f"Illustrative photo of {ont.canonical_name}",
                eligible=eligible,
                blocked_reasons=reasons,
            )
        )

    if blocked_any:
        warnings.append(
            "One or more items in your cart are currently blocked by restaurant status or dietary/allergen restrictions."
        )

    subtotal, total, item_count = compute_cart_totals(
        [(it.unit_price, it.quantity) for it in items_out]
    )
    over_budget = total > profile.budget
    if over_budget:
        warnings.append(
            f"Cart total ₹{total} exceeds your saved budget of ₹{profile.budget}."
        )

    rest_out = CartRestaurantOut(
        id=first_rest.id,
        name=first_rest.name,
        city=first_rest.city,
        cuisine=first_rest.cuisine,
        is_open=first_rest.is_open,
        open_hours=first_rest.open_hours,
        hours_warning=hours_warn,
        eta_minutes=eta_min,
        eta_basis=eta_basis,
    )
    return CartOut(
        cart_id=cart.id,
        restaurant=rest_out,
        version=cart.version,
        items=items_out,
        subtotal=subtotal,
        total=total,
        item_count=item_count,
        budget=profile.budget,
        over_budget=over_budget,
        order_exclude_allergens=order_excl,
        order_diet_override=cart.order_diet_override,
        warnings=warnings,
    )


async def view_cart(
    db: AsyncSession,
    user: User,
    profile: Profile,
    settings: Settings,
) -> CartOut:
    """Return current user's revalidated cart (creates empty row if none yet)."""
    cart = (
        await db.execute(select(Cart).where(Cart.user_id == user.id))
    ).scalar_one_or_none()
    if cart is None:
        cart = await get_or_lock_cart(db, user.id)
        await db.commit()
    return await build_cart_out(db, profile, settings, cart)


async def update_cart_item(
    db: AsyncSession,
    user: User,
    profile: Profile,
    settings: Settings,
    payload: CartItemRequest,
) -> CartOut:
    """Add, increment, set quantity, remove (set 0), or replace restaurant under FOR UPDATE lock."""
    if payload.quantity < 0 or payload.quantity > 50 or (payload.mode == "add" and payload.quantity == 0):
        raise AppError(
            422,
            "INVALID_QUANTITY",
            "Quantity must be between 1 and 50 when adding, or 0..50 when setting.",
            field="quantity",
        )

    cart = await get_or_lock_cart(db, user.id)
    row = (
        await db.execute(
            select(Dish, Restaurant)
            .join(Restaurant, Restaurant.id == Dish.restaurant_id)
            .where(Dish.id == payload.dish_id)
        )
    ).first()
    if row is None:
        raise AppError(404, "NOT_FOUND", "Dish not found.", field="dish_id")
    dish, rest = row[0], row[1]

    existing_items = (
        await db.execute(select(CartItem).where(CartItem.cart_id == cart.id))
    ).scalars().all()
    existing_by_dish = {ci.dish_id: ci for ci in existing_items}

    # Removing an item via mode="set", quantity=0 is allowed even if dish/restaurant turned ineligible
    if payload.mode == "set" and payload.quantity == 0:
        existing = existing_by_dish.get(dish.id)
        if existing is not None:
            await db.delete(existing)
            await db.flush()
            remaining = len(existing_by_dish) - 1
            if remaining == 0:
                cart.restaurant_id = None
                cart.order_exclude_allergens = []
                cart.order_diet_override = None
            cart.version += 1
            await revoke_active_confirmations(db, user.id, reason="cart_modified")
        await db.commit()
        return await build_cart_out(db, profile, settings, cart)

    # Single-restaurant conflict guard (K1)
    if existing_items and cart.restaurant_id and cart.restaurant_id != dish.restaurant_id:
        if not payload.replace:
            cur_rest = (
                await db.execute(select(Restaurant.id, Restaurant.name).where(Restaurant.id == cart.restaurant_id))
            ).first()
            cur_name = cur_rest[1] if cur_rest else cart.restaurant_id
            raise AppError(
                409,
                "CART_CONFLICT",
                f"Your cart already contains items from {cur_name}. Confirm replace=true to switch to {rest.name}.",
                field="dish_id",
                suggestion="Pass replace=true to clear the current cart and add from the new restaurant.",
                details={
                    "current_restaurant": {"id": cart.restaurant_id, "name": cur_name},
                    "incoming_restaurant": {"id": rest.id, "name": rest.name},
                },
            )
        await db.execute(delete(CartItem).where(CartItem.cart_id == cart.id))
        await db.flush()
        existing_by_dish.clear()
        cart.restaurant_id = dish.restaurant_id

    merged_order_alg = sorted(
        (set(cart.order_exclude_allergens) | set(payload.order_exclude_allergens or [])) & ALLERGENS
    )
    eff_diet = stricter_diet(
        stricter_diet(profile.diet, cart.order_diet_override),
        payload.order_diet_override,
    )

    reasons = blocked_reasons(
        diet=eff_diet,
        profile_allergens=profile.allergens,
        dish_veg_type=dish.veg_type,
        dish_jain_friendly=dish.jain_friendly,
        dish_allergens=dish.allergens,
        restaurant_is_open=rest.is_open,
        dish_is_available=dish.is_available,
        extra_exclude_allergens=merged_order_alg,
    )
    if reasons:
        raise AppError(
            422,
            _primary_policy_error_code(reasons),
            f"{dish.name} at {rest.name} cannot be added: {', '.join(reasons)}.",
            field="dish_id",
            details={"blocked_reasons": reasons},
        )

    existing = existing_by_dish.get(dish.id)
    new_qty = (existing.quantity + payload.quantity) if (payload.mode == "add" and existing) else payload.quantity
    if new_qty < 1 or new_qty > 50:
        raise AppError(
            422,
            "INVALID_QUANTITY",
            "Total quantity for a single dish must be between 1 and 50.",
            field="quantity",
        )

    if existing is not None:
        existing.quantity = new_qty
    else:
        db.add(CartItem(cart_id=cart.id, dish_id=dish.id, quantity=new_qty))

    cart.restaurant_id = dish.restaurant_id
    cart.order_exclude_allergens = merged_order_alg
    if payload.order_diet_override:
        cart.order_diet_override = stricter_diet(cart.order_diet_override or "nonveg", payload.order_diet_override)
    cart.version += 1
    await revoke_active_confirmations(db, user.id, reason="cart_modified")
    await db.commit()
    return await build_cart_out(db, profile, settings, cart)
