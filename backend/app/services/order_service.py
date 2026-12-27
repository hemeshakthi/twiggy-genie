"""Atomic order placement, in-app approval, order retrieval, and safe cancellation."""

from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone

from sqlalchemy import delete, desc, select, text, update
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.config import Settings
from app.core.errors import AppError
from app.models.catalogue import Dish, Restaurant
from app.models.commerce import CartItem, Confirmation, Order, OrderEvent, OrderItem
from app.models.users import Profile, User
from app.schemas.commerce import OrderEventOut, OrderItemOut, OrderOut, PlaceOrderRequest
from app.services.cart_service import (
    _primary_policy_error_code,
    get_or_lock_cart,
    resolve_delivery_coordinates,
    stricter_diet,
)
from app.services.eta import calculate_eta_minutes
from app.services.policy import ALLERGENS, blocked_reasons
from app.services.pricing import compute_cart_totals, compute_line_total, compute_snapshot_hash
from app.services.simulator import catch_up_order, catch_up_user_orders

_EVENT_SORT_ORDER = {
    "PLACED": 0,
    "ACCEPTED": 1,
    "PREPARING": 2,
    "OUT_FOR_DELIVERY": 3,
    "DELIVERED": 4,
    "CANCELLED": 5,
}

def _order_to_out(order: Order) -> OrderOut:
    sorted_events = sorted(order.events, key=lambda e: (_EVENT_SORT_ORDER.get(e.status, 9), e.occurred_at))
    sorted_items = sorted(order.items, key=lambda i: i.dish_id)
    return OrderOut(
        order_id=order.id,
        order_number=order.order_number,
        status=order.status,
        awaiting_app_approval=order.awaiting_app_approval,
        restaurant_id=order.restaurant_id,
        restaurant_name=order.restaurant_name,
        subtotal=order.subtotal,
        total=order.total,
        eta_minutes=order.eta_minutes,
        eta_basis=order.eta_basis,
        address_snapshot=order.address_snapshot,
        items=[
            OrderItemOut(
                dish_id=it.dish_id,
                dish_name=it.dish_name,
                concept_id=it.concept_id,
                unit_price=it.unit_price,
                quantity=it.quantity,
                line_total=it.line_total,
                veg_type=it.veg_type,
                allergens=list(it.allergens),
                participant_name=it.participant_name,
            )
            for it in sorted_items
        ],
        events=[
            OrderEventOut(
                status=ev.status,
                occurred_at=ev.occurred_at,
                note=ev.note,
            )
            for ev in sorted_events
        ],
        placed_at=order.placed_at,
        cancelled_at=order.cancelled_at,
        cancel_reason=order.cancel_reason,
        simulated=True,
    )

async def _load_order(db: AsyncSession, order_id: uuid.UUID, user_id: uuid.UUID) -> Order | None:
    return (
        await db.execute(
            select(Order)
            .options(selectinload(Order.items), selectinload(Order.events))
            .where(Order.id == order_id, Order.user_id == user_id)
            .execution_options(populate_existing=True)
        )
    ).scalar_one_or_none()

async def place_order(
    db: AsyncSession,
    user: User,
    profile: Profile,
    settings: Settings,
    payload: PlaceOrderRequest,
) -> tuple[OrderOut, bool]:
    """Claim a valid confirmation atomically under cart row lock and create Order.

    Returns `(order_out, created_now)` so callers can return 201 on create and 200 on idempotent replay.
    """
    if payload.idempotency_key:
        existing_idem = (
            await db.execute(
                select(Order)
                .options(selectinload(Order.items), selectinload(Order.events))
                .where(
                    Order.user_id == user.id,
                    Order.idempotency_key == payload.idempotency_key,
                )
            )
        ).scalar_one_or_none()
        if existing_idem is not None:
            return _order_to_out(existing_idem), False

    cart = await get_or_lock_cart(db, user.id)

    if payload.idempotency_key:
        existing_idem_locked = (
            await db.execute(
                select(Order)
                .options(selectinload(Order.items), selectinload(Order.events))
                .where(
                    Order.user_id == user.id,
                    Order.idempotency_key == payload.idempotency_key,
                )
            )
        ).scalar_one_or_none()
        if existing_idem_locked is not None:
            return _order_to_out(existing_idem_locked), False

    conf = (
        await db.execute(select(Confirmation).where(Confirmation.id == payload.confirmation_id))
    ).scalar_one_or_none()
    if conf is None or conf.user_id != user.id:
        raise AppError(404, "NOT_FOUND", "Confirmation not found.", field="confirmation_id")

    now = datetime.now(timezone.utc)
    if conf.used_at is not None:
        raise AppError(
            409,
            "CONFIRMATION_USED",
            "This confirmation has already been consumed.",
            field="confirmation_id",
            details={"order_id": str(conf.order_id) if conf.order_id else None},
        )
    if conf.revoked_at is not None or conf.cart_version != cart.version:
        raise AppError(
            409,
            "CONFIRMATION_STALE",
            "Order preview is no longer current. Please preview your cart again.",
            field="confirmation_id",
            details={"reason": conf.revoke_reason or "cart_version_changed"},
        )
    if conf.expires_at <= now:
        raise AppError(
            409,
            "CONFIRMATION_EXPIRED",
            "Preview confirmation has expired. Please preview again.",
            field="confirmation_id",
        )

    missing_ack = [req for req in conf.requires_ack if req not in payload.acknowledge]
    if missing_ack:
        raise AppError(
            422,
            "ACK_REQUIRED",
            f"Explicit acknowledgement required for: {', '.join(missing_ack)}.",
            field="acknowledge",
            details={"requires_ack": list(conf.requires_ack), "missing_ack": missing_ack},
        )

    rows = (
        await db.execute(
            select(CartItem, Dish, Restaurant)
            .join(Dish, Dish.id == CartItem.dish_id)
            .join(Restaurant, Restaurant.id == Dish.restaurant_id)
            .where(CartItem.cart_id == cart.id)
            .order_by(CartItem.dish_id)
        )
    ).all()
    if not rows:
        raise AppError(422, "CART_EMPTY", "Cart is empty; cannot place order.")

    rest: Restaurant = rows[0][2]
    eff_diet = stricter_diet(profile.diet, cart.order_diet_override)
    order_alg = sorted(set(cart.order_exclude_allergens) & ALLERGENS)
    all_excluded = sorted((set(profile.allergens) | set(order_alg)) & ALLERGENS)

    live_items: list[dict] = []
    for ci, dish, dish_rest in rows:
        reasons = blocked_reasons(
            diet=eff_diet,
            profile_allergens=profile.allergens,
            dish_veg_type=dish.veg_type,
            dish_jain_friendly=dish.jain_friendly,
            dish_allergens=dish.allergens,
            restaurant_is_open=dish_rest.is_open,
            dish_is_available=dish.is_available,
            extra_exclude_allergens=order_alg,
        )
        if reasons:
            raise AppError(
                422,
                _primary_policy_error_code(reasons),
                f"{dish.name} cannot be ordered now: {', '.join(reasons)}.",
                details={"dish_id": dish.id, "blocked_reasons": reasons},
            )
        live_items.append(
            {
                "dish_id": dish.id,
                "dish_name": dish.name,
                "concept_id": dish.concept_id,
                "unit_price": dish.price,
                "quantity": ci.quantity,
                "line_total": compute_line_total(dish.price, ci.quantity),
                "veg_type": dish.veg_type,
                "jain_friendly": dish.jain_friendly,
                "is_available": dish.is_available,
                "allergens": list(dish.allergens),
                "prep_minutes": dish.prep_minutes,
            }
        )

    addr_snapshot, ref_lat, ref_lng, eta_basis = await resolve_delivery_coordinates(
        db, profile, rest.city
    )
    live_hash = compute_snapshot_hash(
        user_id=str(user.id),
        restaurant_id=rest.id,
        restaurant_is_open=rest.is_open,
        items=live_items,
        address_snapshot=addr_snapshot,
        effective_diet=eff_diet,
        excluded_allergens=all_excluded,
        max_total=None,
    )
    if live_hash != conf.snapshot_hash:
        conf.revoked_at = now
        conf.revoke_reason = "snapshot_mismatch"
        await db.commit()
        raise AppError(
            409,
            "CONFIRMATION_STALE",
            "Dish prices, availability, address, or dietary settings changed since preview.",
            field="confirmation_id",
        )

    new_order_id = uuid.uuid4()
    claimed = (
        await db.execute(
            update(Confirmation)
            .where(
                Confirmation.id == conf.id,
                Confirmation.user_id == user.id,
                Confirmation.used_at.is_(None),
                Confirmation.revoked_at.is_(None),
                Confirmation.expires_at > now,
                Confirmation.cart_version == cart.version,
            )
            .values(used_at=now, order_id=new_order_id)
            .returning(Confirmation.id)
        )
    ).scalar_one_or_none()
    if claimed is None:
        raise AppError(
            409,
            "CONFIRMATION_USED",
            "Confirmation could not be claimed cleanly; please preview again.",
            field="confirmation_id",
        )

    subtotal, total, _ = compute_cart_totals([(it["unit_price"], it["quantity"]) for it in live_items])
    max_prep = max(int(it["prep_minutes"]) for it in live_items)
    eta_min = calculate_eta_minutes(
        max_prep,
        ref_lat,
        ref_lng,
        float(rest.lat),
        float(rest.lng),
        speed_kmh=settings.eta_speed_kmh,
    )
    seq_val = (await db.execute(text("SELECT nextval('order_number_seq')"))).scalar_one()
    order_number = f"TG-{seq_val}"

    awaiting_approval = bool(profile.require_app_approval)
    order = Order(
        id=new_order_id,
        order_number=order_number,
        user_id=user.id,
        restaurant_id=rest.id,
        restaurant_name=rest.name,
        confirmation_id=conf.id,
        idempotency_key=payload.idempotency_key,
        status="PLACED",
        awaiting_app_approval=awaiting_approval,
        subtotal=subtotal,
        total=total,
        eta_minutes=eta_min,
        eta_basis=eta_basis,
        address_snapshot=addr_snapshot,
        due_accepted_at=now + timedelta(seconds=settings.sim_accepted_seconds),
        due_preparing_at=now + timedelta(seconds=settings.sim_preparing_seconds),
        due_out_for_delivery_at=now + timedelta(seconds=settings.sim_out_for_delivery_seconds),
        due_delivered_at=now + timedelta(seconds=settings.sim_delivered_seconds),
        placed_at=now,
    )
    db.add(order)
    await db.flush()

    for it in live_items:
        db.add(
            OrderItem(
                order_id=order.id,
                dish_id=it["dish_id"],
                dish_name=it["dish_name"],
                concept_id=it["concept_id"],
                unit_price=it["unit_price"],
                quantity=it["quantity"],
                line_total=it["line_total"],
                veg_type=it["veg_type"],
                allergens=it["allergens"],
            )
        )

    placed_note = (
        "Order placed; awaiting explicit in-app approval."
        if awaiting_approval
        else "Order placed (simulated)."
    )
    db.add(
        OrderEvent(
            order_id=order.id,
            status="PLACED",
            occurred_at=now,
            note=placed_note,
        )
    )

    await db.execute(delete(CartItem).where(CartItem.cart_id == cart.id))
    cart.restaurant_id = None
    cart.order_exclude_allergens = []
    cart.order_diet_override = None
    cart.version += 1
    await db.commit()

    created_order = await _load_order(db, order.id, user.id)
    assert created_order is not None
    return _order_to_out(created_order), True

async def list_orders(db: AsyncSession, user: User) -> list[OrderOut]:
    """Catch up overdue active orders for current user and return history ordered newest-first."""
    rows = (
        await db.execute(
            select(Order)
            .options(selectinload(Order.items), selectinload(Order.events))
            .where(Order.user_id == user.id)
            .order_by(desc(Order.placed_at))
        )
    ).scalars().all()

    cur_now = datetime.now(timezone.utc)
    overdue_ids = [
        o.id
        for o in rows
        if o.status not in ("DELIVERED", "CANCELLED")
        and not o.awaiting_app_approval
        and o.due_accepted_at <= cur_now
    ]
    if overdue_ids:
        uid = user.id
        for oid in overdue_ids:
            await catch_up_order(db, oid, now=cur_now)
        for o in rows:
            db.expire(o)
        rows = (
            await db.execute(
                select(Order)
                .options(selectinload(Order.items), selectinload(Order.events))
                .where(Order.user_id == uid)
                .order_by(desc(Order.placed_at))
                .execution_options(populate_existing=True)
            )
        ).scalars().all()

    return [_order_to_out(o) for o in rows]

async def get_order(db: AsyncSession, user: User, order_id: uuid.UUID) -> OrderOut:
    """Catch up overdue simulated events and return owned order or 404."""
    uid = user.id
    order = await _load_order(db, order_id, uid)
    if order is None:
        raise AppError(404, "NOT_FOUND", "Order not found.", field="order_id")

    cur_now = datetime.now(timezone.utc)
    if (
        order.status not in ("DELIVERED", "CANCELLED")
        and not order.awaiting_app_approval
        and order.due_accepted_at <= cur_now
    ):
        oid = order.id
        await catch_up_order(db, oid, now=cur_now)
        db.expire(order)
        refreshed = await _load_order(db, oid, uid)
        assert refreshed is not None
        return _order_to_out(refreshed)

    return _order_to_out(order)

async def approve_order(
    db: AsyncSession,
    user: User,
    order_id: uuid.UUID,
    settings: Settings,
) -> OrderOut:
    """Clear awaiting_app_approval flag and start simulated lifecycle timers."""
    now = datetime.now(timezone.utc)
    res = await db.execute(
        update(Order)
        .where(
            Order.id == order_id,
            Order.user_id == user.id,
            Order.status == "PLACED",
            Order.awaiting_app_approval.is_(True),
        )
        .values(
            awaiting_app_approval=False,
            app_approved_at=now,
            due_accepted_at=now + timedelta(seconds=settings.sim_accepted_seconds),
            due_preparing_at=now + timedelta(seconds=settings.sim_preparing_seconds),
            due_out_for_delivery_at=now + timedelta(seconds=settings.sim_out_for_delivery_seconds),
            due_delivered_at=now + timedelta(seconds=settings.sim_delivered_seconds),
        )
    )
    if not res.rowcount:
        order = (
            await db.execute(select(Order).where(Order.id == order_id, Order.user_id == user.id))
        ).scalar_one_or_none()
        if order is None:
            raise AppError(404, "NOT_FOUND", "Order not found.", field="order_id")
        raise AppError(
            409,
            "APPROVAL_NOT_PENDING",
            f"Order is not awaiting app approval (status: {order.status}).",
        )
    await db.commit()
    refreshed = await _load_order(db, order_id, user.id)
    assert refreshed is not None
    return _order_to_out(refreshed)

async def cancel_order(
    db: AsyncSession,
    user: User,
    order_id: uuid.UUID,
    *,
    reason: str | None = None,
) -> OrderOut:
    """Cancel order atomically only while in PLACED or ACCEPTED after catching up overdue stages."""
    order = (
        await db.execute(select(Order).where(Order.id == order_id, Order.user_id == user.id))
    ).scalar_one_or_none()
    if order is None:
        raise AppError(404, "NOT_FOUND", "Order not found.", field="order_id")

    await catch_up_order(db, order.id)

    now = datetime.now(timezone.utc)
    clean_reason = reason.strip() if reason and reason.strip() else "Cancelled by user"
    updated = (
        await db.execute(
            update(Order)
            .where(
                Order.id == order.id,
                Order.user_id == user.id,
                Order.status.in_(("PLACED", "ACCEPTED")),
            )
            .values(
                status="CANCELLED",
                awaiting_app_approval=False,
                cancelled_at=now,
                cancel_reason=clean_reason,
            )
            .returning(Order.status)
        )
    ).scalar_one_or_none()

    if updated is None:
        refreshed = await _load_order(db, order.id, user.id)
        current_status = refreshed.status if refreshed else order.status
        raise AppError(
            409,
            "ORDER_NOT_CANCELLABLE",
            f"Order cannot be cancelled once status is {current_status}.",
            details={"status": current_status},
        )

    await db.execute(
        pg_insert(OrderEvent)
        .values(
            id=uuid.uuid4(),
            order_id=order.id,
            status="CANCELLED",
            occurred_at=now,
            note=f"Order cancelled: {clean_reason}",
        )
        .on_conflict_do_nothing(constraint="uq_order_events_order_status")
    )
    await db.commit()
    refreshed = await _load_order(db, order.id, user.id)
    assert refreshed is not None
    return _order_to_out(refreshed)
