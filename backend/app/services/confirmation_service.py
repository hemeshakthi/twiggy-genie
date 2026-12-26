"""Order preview, snapshot hashing, and single-use bound confirmation token service."""

from __future__ import annotations

import secrets
from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.core.errors import AppError
from app.models.catalogue import Dish, FoodOntology, Restaurant
from app.models.commerce import CartItem, Confirmation
from app.models.users import Profile, User
from app.schemas.commerce import (
    CartItemOut,
    CartRestaurantOut,
    OrderPreviewRequest,
    OrderPreviewResponse,
)
from app.services.cart_service import (
    _primary_policy_error_code,
    get_or_lock_cart,
    resolve_delivery_coordinates,
    revoke_active_confirmations,
    stricter_diet,
)
from app.services.eta import calculate_eta_minutes
from app.services.policy import ALLERGENS, blocked_reasons, parse_open_hours_ist
from app.services.pricing import (
    CROSS_CONTACT_WARNING,
    HIGH_VALUE_THRESHOLD_INR,
    compute_cart_totals,
    compute_line_total,
    compute_snapshot_hash,
)


async def preview_order(
    db: AsyncSession,
    user: User,
    profile: Profile,
    settings: Settings,
    payload: OrderPreviewRequest | None = None,
) -> OrderPreviewResponse:
    """Validate cart atomically, compute hash-bound snapshot, and mint single-use confirmation ID."""
    req = payload or OrderPreviewRequest()
    cart = await get_or_lock_cart(db, user.id)

    rows = (
        await db.execute(
            select(CartItem, Dish, Restaurant, FoodOntology)
            .join(Dish, Dish.id == CartItem.dish_id)
            .join(Restaurant, Restaurant.id == Dish.restaurant_id)
            .join(FoodOntology, FoodOntology.concept_id == Dish.concept_id)
            .where(CartItem.cart_id == cart.id)
            .order_by(CartItem.dish_id)
        )
    ).all()
    if not rows:
        raise AppError(
            422,
            "CART_EMPTY",
            "Cannot preview order: your cart is empty.",
            suggestion="Add at least one eligible dish before previewing.",
        )

    merged_order_alg = sorted(
        (set(cart.order_exclude_allergens) | set(req.order_exclude_allergens or [])) & ALLERGENS
    )
    if merged_order_alg != sorted(cart.order_exclude_allergens):
        cart.order_exclude_allergens = merged_order_alg
        cart.version += 1

    eff_diet = stricter_diet(profile.diet, cart.order_diet_override)
    all_excluded = sorted((set(profile.allergens) | set(merged_order_alg)) & ALLERGENS)
    rest: Restaurant = rows[0][2]

    items_out: list[CartItemOut] = []
    snapshot_items: list[dict] = []
    for ci, dish, dish_rest, ont in rows:
        reasons = blocked_reasons(
            diet=eff_diet,
            profile_allergens=profile.allergens,
            dish_veg_type=dish.veg_type,
            dish_jain_friendly=dish.jain_friendly,
            dish_allergens=dish.allergens,
            restaurant_is_open=dish_rest.is_open,
            dish_is_available=dish.is_available,
            extra_exclude_allergens=merged_order_alg,
        )
        if reasons:
            raise AppError(
                422,
                _primary_policy_error_code(reasons),
                f"{dish.name} at {dish_rest.name} failed checkout policy revalidation: {', '.join(reasons)}.",
                field="dish_id",
                details={"dish_id": dish.id, "blocked_reasons": reasons},
            )
        line_total = compute_line_total(dish.price, ci.quantity)
        items_out.append(
            CartItemOut(
                dish_id=dish.id,
                name=dish.name,
                variant_label=dish.variant_label,
                concept_id=dish.concept_id,
                unit_price=dish.price,
                quantity=ci.quantity,
                line_total=line_total,
                veg_type=dish.veg_type,
                jain_friendly=dish.jain_friendly,
                allergens=list(dish.allergens),
                is_available=dish.is_available,
                image_url=f"/images/web/{ont.image_slug}.webp",
                image_alt=f"Illustrative photo of {ont.canonical_name}",
                eligible=True,
                blocked_reasons=[],
            )
        )
        snapshot_items.append(
            {
                "dish_id": dish.id,
                "dish_name": dish.name,
                "variant_label": dish.variant_label,
                "concept_id": dish.concept_id,
                "unit_price": dish.price,
                "quantity": ci.quantity,
                "line_total": line_total,
                "veg_type": dish.veg_type,
                "jain_friendly": dish.jain_friendly,
                "is_available": dish.is_available,
                "allergens": list(dish.allergens),
            }
        )

    subtotal, total, _ = compute_cart_totals([(it.unit_price, it.quantity) for it in items_out])

    # Explicit request max_total is a hard ceiling (B1)
    if req.max_total is not None and total > req.max_total:
        raise AppError(
            422,
            "BUDGET_EXCEEDED",
            f"Order total ₹{total} exceeds your stated limit of ₹{req.max_total}.",
            field="max_total",
            details={"total": total, "max_total": req.max_total},
        )

    addr_snapshot, ref_lat, ref_lng, eta_basis = await resolve_delivery_coordinates(
        db, profile, rest.city
    )
    max_prep = max(int(r[1].prep_minutes) for r in rows)
    eta_min = calculate_eta_minutes(
        max_prep,
        ref_lat,
        ref_lng,
        float(rest.lat),
        float(rest.lng),
        speed_kmh=settings.eta_speed_kmh,
    )
    _, hours_warn = parse_open_hours_ist(rest.open_hours)

    requires_ack: list[str] = []
    warnings: list[str] = []
    if hours_warn:
        warnings.append(hours_warn)
    if total > profile.budget:
        requires_ack.append("over_budget")
        warnings.append(
            f"Order total ₹{total} exceeds your saved profile budget of ₹{profile.budget}."
        )
    if total > HIGH_VALUE_THRESHOLD_INR:
        requires_ack.append("high_value")
        warnings.append(
            f"Order total ₹{total} is above ₹{HIGH_VALUE_THRESHOLD_INR} and requires explicit high-value acknowledgement."
        )

    snapshot_hash = compute_snapshot_hash(
        user_id=str(user.id),
        restaurant_id=rest.id,
        restaurant_is_open=rest.is_open,
        items=snapshot_items,
        address_snapshot=addr_snapshot,
        effective_diet=eff_diet,
        excluded_allergens=all_excluded,
        max_total=None,
    )

    await revoke_active_confirmations(db, user.id, reason="superseded_by_new_preview")

    now = datetime.now(timezone.utc)
    expires_at = now + timedelta(seconds=settings.order_confirmation_ttl_seconds)
    conf_id = f"cfm_{secrets.token_urlsafe(24)}"

    conf = Confirmation(
        id=conf_id,
        user_id=user.id,
        cart_id=cart.id,
        cart_version=cart.version,
        restaurant_id=rest.id,
        items_snapshot=snapshot_items,
        snapshot_hash=snapshot_hash,
        subtotal=subtotal,
        total=total,
        eta_minutes=eta_min,
        eta_basis=eta_basis,
        address_snapshot=addr_snapshot,
        requires_ack=requires_ack,
        expires_at=expires_at,
    )
    db.add(conf)
    await db.commit()

    rest_out = CartRestaurantOut(
        id=rest.id,
        name=rest.name,
        city=rest.city,
        cuisine=rest.cuisine,
        is_open=rest.is_open,
        open_hours=rest.open_hours,
        hours_warning=hours_warn,
        eta_minutes=eta_min,
        eta_basis=eta_basis,
    )
    return OrderPreviewResponse(
        valid=True,
        confirmation_id=conf_id,
        expires_at=expires_at,
        cart_version=cart.version,
        snapshot_hash=snapshot_hash,
        restaurant=rest_out,
        items=items_out,
        subtotal=subtotal,
        total=total,
        eta_minutes=eta_min,
        eta_basis=eta_basis,
        address_summary=addr_snapshot,
        diet_allergen_summary={
            "effective_diet": eff_diet,
            "profile_allergens": list(profile.allergens),
            "order_exclude_allergens": merged_order_alg,
        },
        cross_contact_warning=CROSS_CONTACT_WARNING,
        requires_ack=requires_ack,
        warnings=warnings,
    )
