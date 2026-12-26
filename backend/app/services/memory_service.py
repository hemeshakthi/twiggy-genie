"""Derived preference memory service (G2): >=3 similar real orders, live policy revalidation, delete/clear."""

from __future__ import annotations

import uuid
from collections import defaultdict
from datetime import datetime, timezone

from sqlalchemy import delete, desc, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.config import Settings
from app.core.errors import AppError
from app.models.catalogue import Dish, FoodOntology, Restaurant
from app.models.commerce import Order
from app.models.memory import PreferenceMemory
from app.models.users import Profile, User
from app.schemas.commerce import CartItemRequest
from app.schemas.memory import LoadMemoryResponse, MemoryDishStatusOut, MemoryItemOut, MemoryListOut
from app.services.cart_service import update_cart_item, view_cart
from app.services.policy import blocked_reasons

MIN_SIMILAR_ORDERS_FOR_USUAL = 3


def _order_signature(order: Order) -> str | None:
    if not order.items:
        return None
    parts = sorted(f"{it.concept_id}:{it.quantity}" for it in order.items)
    return f"usual:{order.restaurant_id}:" + "|".join(parts)


async def sync_user_memories(db: AsyncSession, user: User, profile: Profile) -> int:
    """Derive/refresh preference_memories solely from user's real non-cancelled orders (>=3 threshold)."""
    order_stmt = (
        select(Order)
        .options(selectinload(Order.items))
        .where(Order.user_id == user.id, Order.status != "CANCELLED")
        .order_by(desc(Order.placed_at))
    )
    if profile.memory_cleared_at is not None:
        order_stmt = order_stmt.where(Order.placed_at > profile.memory_cleared_at)

    orders = list((await db.execute(order_stmt)).scalars().all())
    existing_rows = list(
        (
            await db.execute(
                select(PreferenceMemory).where(PreferenceMemory.user_id == user.id)
            )
        )
        .scalars()
        .all()
    )
    by_key = {row.memory_key: row for row in existing_rows}

    grouped: dict[str, list[Order]] = defaultdict(list)
    for ord_row in orders:
        sig = _order_signature(ord_row)
        if sig:
            grouped[sig].append(ord_row)

    changed = False
    for key, matching_orders in grouped.items():
        existing = by_key.get(key)
        excluded_ids = set(existing.excluded_order_ids or []) if existing else set()
        eligible_orders = [o for o in matching_orders if str(o.id) not in excluded_ids]
        if len(eligible_orders) < MIN_SIMILAR_ORDERS_FOR_USUAL:
            continue

        latest = eligible_orders[0]
        dish_desc = ", ".join(f"{it.quantity}× {it.dish_name}" for it in sorted(latest.items, key=lambda i: i.dish_id))
        summary = f"Usual at {latest.restaurant_name}: {dish_desc} (from {len(eligible_orders)} similar orders)"
        items_payload = [
            {
                "dish_id": it.dish_id,
                "dish_name": it.dish_name,
                "concept_id": it.concept_id,
                "quantity": it.quantity,
                "recorded_unit_price": it.unit_price,
            }
            for it in sorted(latest.items, key=lambda i: i.dish_id)
        ]
        source_ids = [str(o.id) for o in eligible_orders]

        if existing is None:
            db.add(
                PreferenceMemory(
                    id=uuid.uuid4(),
                    user_id=user.id,
                    memory_key=key,
                    kind="usual_order",
                    restaurant_id=latest.restaurant_id,
                    summary=summary,
                    items_json=items_payload,
                    source_order_ids=source_ids,
                    excluded_order_ids=[],
                    sample_count=len(eligible_orders),
                    deleted_at=None,
                )
            )
            changed = True
        else:
            existing.summary = summary
            existing.items_json = items_payload
            existing.source_order_ids = source_ids
            existing.sample_count = len(eligible_orders)
            existing.deleted_at = None
            changed = True

    if changed:
        await db.commit()
    return len(orders)


async def list_memories(db: AsyncSession, user: User, profile: Profile, settings: Settings) -> MemoryListOut:
    """Return user's active preference memories, revalidating each against current diet/allergen/open/price rules."""
    total_completed = await sync_user_memories(db, user, profile)
    rows = list(
        (
            await db.execute(
                select(PreferenceMemory)
                .where(PreferenceMemory.user_id == user.id, PreferenceMemory.deleted_at.is_(None))
                .order_by(desc(PreferenceMemory.sample_count), desc(PreferenceMemory.updated_at))
            )
        )
        .scalars()
        .all()
    )
    if not rows:
        return MemoryListOut(
            memories=[],
            total_completed_orders=total_completed,
            min_orders_required=MIN_SIMILAR_ORDERS_FOR_USUAL,
        )

    rest_ids = {r.restaurant_id for r in rows}
    dish_ids = {it["dish_id"] for r in rows for it in r.items_json}
    source_uuid_set = {uuid.UUID(oid) for r in rows for oid in r.source_order_ids}

    rests = {
        r.id: r
        for r in (await db.execute(select(Restaurant).where(Restaurant.id.in_(rest_ids)))).scalars().all()
    }
    dishes = {
        d.id: d
        for d in (await db.execute(select(Dish).where(Dish.id.in_(dish_ids)))).scalars().all()
    }
    concepts = {d.concept_id for d in dishes.values()}
    onts = {
        o.concept_id: o
        for o in (await db.execute(select(FoodOntology).where(FoodOntology.concept_id.in_(concepts)))).scalars().all()
    }
    order_nums = {
        str(o.id): o.order_number
        for o in (
            await db.execute(select(Order).where(Order.id.in_(source_uuid_set), Order.user_id == user.id))
        )
        .scalars()
        .all()
    }

    out_items: list[MemoryItemOut] = []
    for row in rows:
        rest = rests.get(row.restaurant_id)
        item_statuses: list[MemoryDishStatusOut] = []
        eligible_all = bool(rest is not None and rest.is_open)
        any_price_changed = False
        total_current = 0
        blocked_msgs: list[str] = []

        if rest is None:
            blocked_msgs.append("Restaurant no longer exists in catalogue.")
            eligible_all = False
        elif not rest.is_open:
            blocked_msgs.append(f"{rest.name} is currently closed.")

        for line in row.items_json:
            did = line["dish_id"]
            qty = int(line.get("quantity", 1))
            rec_price = int(line.get("recorded_unit_price", 0))
            dish = dishes.get(did)
            ont = onts.get(dish.concept_id) if dish else None

            if dish is None or rest is None:
                reasons = ["DISH_UNAVAILABLE"]
                eligible_all = False
                blocked_msgs.append(f"{line['dish_name']} is no longer available.")
                item_statuses.append(
                    MemoryDishStatusOut(
                        dish_id=did,
                        dish_name=line["dish_name"],
                        concept_id=line["concept_id"],
                        quantity=qty,
                        recorded_unit_price=rec_price,
                        current_unit_price=None,
                        price_changed=False,
                        eligible=False,
                        blocked_reasons=reasons,
                        image_url=f"/images/web/{line['concept_id']}.webp",
                        image_alt=f"Illustrative photo of {line['dish_name']}",
                    )
                )
                continue

            reasons = blocked_reasons(
                diet=profile.diet,
                profile_allergens=profile.allergens,
                dish_veg_type=dish.veg_type,
                dish_jain_friendly=dish.jain_friendly,
                dish_allergens=dish.allergens,
                restaurant_is_open=rest.is_open,
                dish_is_available=dish.is_available,
            )
            eligible = len(reasons) == 0
            if not eligible:
                eligible_all = False
                blocked_msgs.append(f"{dish.name}: {', '.join(reasons)}")

            price_changed = dish.price != rec_price
            if price_changed:
                any_price_changed = True
            total_current += dish.price * qty
            slug = ont.image_slug if ont else dish.concept_id

            item_statuses.append(
                MemoryDishStatusOut(
                    dish_id=dish.id,
                    dish_name=dish.name,
                    concept_id=dish.concept_id,
                    quantity=qty,
                    recorded_unit_price=rec_price,
                    current_unit_price=dish.price,
                    price_changed=price_changed,
                    eligible=eligible,
                    blocked_reasons=reasons,
                    image_url=f"/images/web/{slug}.webp",
                    image_alt=f"Illustrative photo of {ont.canonical_name if ont else dish.name}",
                )
            )

        out_items.append(
            MemoryItemOut(
                id=row.id,
                kind=row.kind,
                memory_key=row.memory_key,
                summary=row.summary,
                restaurant_id=row.restaurant_id,
                restaurant_name=rest.name if rest else row.restaurant_id,
                restaurant_is_open=bool(rest.is_open) if rest else False,
                sample_count=row.sample_count,
                source_order_ids=list(row.source_order_ids),
                source_order_numbers=[order_nums.get(oid, oid[:8]) for oid in row.source_order_ids],
                items=item_statuses,
                eligible_all=eligible_all,
                blocked_summary=" ".join(dict.fromkeys(blocked_msgs)) if blocked_msgs else None,
                price_changed=any_price_changed,
                total_current_price=total_current,
                updated_at=row.updated_at,
            )
        )

    return MemoryListOut(
        memories=out_items,
        total_completed_orders=total_completed,
        min_orders_required=MIN_SIMILAR_ORDERS_FOR_USUAL,
    )


async def delete_memory_item(db: AsyncSession, user: User, memory_id: uuid.UUID) -> dict[str, bool]:
    """Delete a single preference memory and suppress its existing source orders from re-deriving."""
    row = (
        await db.execute(
            select(PreferenceMemory).where(
                PreferenceMemory.id == memory_id,
                PreferenceMemory.user_id == user.id,
                PreferenceMemory.deleted_at.is_(None),
            )
        )
    ).scalar_one_or_none()
    if row is None:
        raise AppError(404, "MEMORY_NOT_FOUND", "Preference memory not found.")

    row.excluded_order_ids = sorted(set(row.excluded_order_ids or []) | set(row.source_order_ids or []))
    row.deleted_at = datetime.now(timezone.utc)
    await db.commit()
    return {"ok": True}


async def clear_all_memories(db: AsyncSession, user: User, profile: Profile) -> dict[str, bool]:
    """Delete all learned memories and advance memory_cleared_at so old orders stay forgotten."""
    await db.execute(delete(PreferenceMemory).where(PreferenceMemory.user_id == user.id))
    profile.memory_cleared_at = datetime.now(timezone.utc)
    await db.commit()
    return {"ok": True}


async def load_memory_into_cart(
    db: AsyncSession,
    user: User,
    profile: Profile,
    settings: Settings,
    memory_id: uuid.UUID,
    *,
    replace: bool = False,
) -> LoadMemoryResponse:
    """Revalidate every dish in a preference memory against current policy/open/price before updating cart."""
    listing = await list_memories(db, user, profile, settings)
    mem = next((m for m in listing.memories if m.id == memory_id), None)
    if mem is None:
        raise AppError(404, "MEMORY_NOT_FOUND", "Preference memory not found.")

    if not mem.restaurant_is_open:
        raise AppError(
            422,
            "RESTAURANT_CLOSED",
            f"{mem.restaurant_name} is currently closed and cannot accept your usual order.",
        )

    eligible_lines = [it for it in mem.items if it.eligible]
    skipped = [
        {"dish_id": it.dish_id, "dish_name": it.dish_name, "blocked_reasons": it.blocked_reasons}
        for it in mem.items
        if not it.eligible
    ]
    if not eligible_lines:
        raise AppError(
            422,
            "POLICY_BLOCKED",
            mem.blocked_summary or "None of the dishes in this memory pass your current dietary/allergen guardrails.",
            details={"skipped_items": skipped},
        )

    warnings: list[str] = []
    if mem.price_changed:
        warnings.append("Menu prices changed since your earlier orders; current catalogue prices applied.")
    if skipped:
        warnings.append(f"Skipped {len(skipped)} item(s) blocked by your current profile or availability rules.")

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
    return LoadMemoryResponse(cart=cart, skipped_items=skipped, warnings=warnings)
