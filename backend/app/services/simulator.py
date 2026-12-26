"""Database-driven persisted order lifecycle simulator and idempotent catch-up."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone

from sqlalchemy import select, update
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.commerce import Order, OrderEvent

SIMULATION_STAGES: tuple[tuple[str, str, str, str], ...] = (
    ("PLACED", "ACCEPTED", "due_accepted_at", "Restaurant accepted order (simulated)."),
    ("ACCEPTED", "PREPARING", "due_preparing_at", "Kitchen is preparing your order (simulated)."),
    (
        "PREPARING",
        "OUT_FOR_DELIVERY",
        "due_out_for_delivery_at",
        "Delivery partner picked up your order (simulated).",
    ),
    ("OUT_FOR_DELIVERY", "DELIVERED", "due_delivered_at", "Order delivered (simulated)."),
)


async def catch_up_order(
    db: AsyncSession,
    order_id: uuid.UUID,
    *,
    now: datetime | None = None,
) -> None:
    """Advance an active order sequentially through all overdue simulated stages without duplicates."""
    cur_now = now or datetime.now(timezone.utc)
    order = (
        await db.execute(select(Order).where(Order.id == order_id))
    ).scalar_one_or_none()
    if order is None or order.status in ("DELIVERED", "CANCELLED") or order.awaiting_app_approval:
        return

    progressed = False
    for expected_status, next_status, due_attr, note in SIMULATION_STAGES:
        # Refresh in-memory view against each conditional transition step
        due_at: datetime = getattr(order, due_attr)
        if order.status == expected_status and cur_now >= due_at:
            res = await db.execute(
                update(Order)
                .where(
                    Order.id == order.id,
                    Order.status == expected_status,
                    Order.awaiting_app_approval.is_(False),
                )
                .values(status=next_status)
            )
            if res.rowcount and res.rowcount > 0:
                await db.execute(
                    pg_insert(OrderEvent)
                    .values(
                        id=uuid.uuid4(),
                        order_id=order.id,
                        status=next_status,
                        occurred_at=due_at,
                        note=note,
                    )
                    .on_conflict_do_nothing(constraint="uq_order_events_order_status")
                )
                order.status = next_status
                progressed = True
            else:
                # Reload if another concurrent reader/canceller transitioned the row
                await db.refresh(order)

    if progressed:
        await db.commit()


async def catch_up_user_orders(
    db: AsyncSession,
    user_id: uuid.UUID,
    *,
    now: datetime | None = None,
) -> None:
    """Catch up all non-terminal orders for a user before listing."""
    cur_now = now or datetime.now(timezone.utc)
    active_ids = (
        await db.execute(
            select(Order.id).where(
                Order.user_id == user_id,
                Order.status.notin_(("DELIVERED", "CANCELLED")),
                Order.awaiting_app_approval.is_(False),
            )
        )
    ).scalars().all()
    for oid in active_ids:
        await catch_up_order(db, oid, now=cur_now)
