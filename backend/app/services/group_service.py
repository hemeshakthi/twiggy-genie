"""Group ordering service: expiring invite tokens, per-participant safety, late-edit invalidation, and owner-only checkout."""

from __future__ import annotations

import secrets
import uuid
from datetime import datetime, timedelta, timezone

from sqlalchemy import delete, desc, select, text, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.config import Settings
from app.core.errors import AppError
from app.core.security import hash_token
from app.models.catalogue import Dish, FoodOntology, Restaurant
from app.models.commerce import Confirmation, Order, OrderEvent, OrderItem
from app.models.group_context import Group, GroupItem, GroupParticipant
from app.models.users import Profile, User
from app.schemas.commerce import (
    CartItemOut,
    CartRestaurantOut,
    OrderOut,
    OrderPreviewResponse,
)
from app.schemas.group_context import (
    CreateGroupRequest,
    CreateGroupResponse,
    GroupItemMutationRequest,
    GroupItemOut,
    GroupListItemOut,
    GroupParticipantOut,
    GroupPlaceOrderRequest,
    GroupStateOut,
    JoinGroupRequest,
    JoinGroupResponse,
)
from app.services.cart_service import resolve_delivery_coordinates
from app.services.eta import calculate_eta_minutes
from app.services.order_service import _load_order, _order_to_out
from app.services.policy import ALLERGENS, blocked_reasons, parse_open_hours_ist
from app.services.pricing import (
    CROSS_CONTACT_WARNING,
    HIGH_VALUE_THRESHOLD_INR,
    compute_cart_totals,
    compute_line_total,
    compute_snapshot_hash,
)

BUDGET_SPLIT_NOTE = "Informational per-person split only — no payment processing is performed."


async def _revoke_group_confirmations(db: AsyncSession, group_id: uuid.UUID, *, reason: str) -> None:
    await db.execute(
        update(Confirmation)
        .where(
            Confirmation.group_id == group_id,
            Confirmation.used_at.is_(None),
            Confirmation.revoked_at.is_(None),
        )
        .values(revoked_at=datetime.now(timezone.utc), revoke_reason=reason)
    )


async def _lock_group(db: AsyncSession, group_id: uuid.UUID) -> Group:
    grp = (
        await db.execute(
            select(Group).where(Group.id == group_id).with_for_update()
        )
    ).scalar_one_or_none()
    if grp is None:
        raise AppError(404, "GROUP_NOT_FOUND", "Group order session not found.")
    now = datetime.now(timezone.utc)
    if grp.status in ("OPEN", "PREVIEWED") and now >= grp.expires_at:
        grp.status = "EXPIRED"
        grp.active_confirmation_id = None
        await _revoke_group_confirmations(db, grp.id, reason="group_expired")
        await db.commit()
    return grp


async def _build_group_state(
    db: AsyncSession,
    grp: Group,
    actor: GroupParticipant,
    settings: Settings,
) -> GroupStateOut:
    participants = list(
        (
            await db.execute(
                select(GroupParticipant)
                .where(GroupParticipant.group_id == grp.id)
                .order_by(GroupParticipant.joined_at)
            )
        )
        .scalars()
        .all()
    )
    active_parts = [p for p in participants if p.status == "ACTIVE"]
    part_map = {p.id: p for p in active_parts}

    item_rows = (
        await db.execute(
            select(GroupItem, Dish, Restaurant, FoodOntology)
            .join(Dish, Dish.id == GroupItem.dish_id)
            .join(Restaurant, Restaurant.id == Dish.restaurant_id)
            .join(FoodOntology, FoodOntology.concept_id == Dish.concept_id)
            .where(GroupItem.group_id == grp.id)
            .order_by(GroupItem.updated_at, GroupItem.dish_id)
        )
    ).all()

    rest_out: CartRestaurantOut | None = None
    if grp.restaurant_id:
        rest = (
            await db.execute(select(Restaurant).where(Restaurant.id == grp.restaurant_id))
        ).scalar_one_or_none()
        if rest is not None:
            owner_profile = (
                await db.execute(select(Profile).where(Profile.user_id == grp.owner_user_id))
            ).scalar_one_or_none()
            ref_lat, ref_lng, eta_basis = (
                (owner_profile.lat, owner_profile.lng, "owner location estimate")
                if owner_profile is not None
                else (float(rest.lat), float(rest.lng), "city-centre estimate")
            )
            if owner_profile is not None:
                _, ref_lat, ref_lng, eta_basis = await resolve_delivery_coordinates(
                    db, owner_profile, rest.city
                )
            max_prep = max((int(d.prep_minutes) for _, d, _, _ in item_rows), default=15)
            eta_min = calculate_eta_minutes(
                max_prep,
                ref_lat,
                ref_lng,
                float(rest.lat),
                float(rest.lng),
                speed_kmh=settings.eta_speed_kmh,
            )
            _, hours_warn = parse_open_hours_ist(rest.open_hours)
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

    items_out: list[GroupItemOut] = []
    subtotals_by_part: dict[uuid.UUID, int] = {p.id: 0 for p in active_parts}
    line_pairs: list[tuple[int, int]] = []
    warnings: list[str] = []

    for gi, dish, dish_rest, ont in item_rows:
        owner_part = part_map.get(gi.participant_id)
        if owner_part is None:
            continue
        reasons = blocked_reasons(
            diet=owner_part.diet,
            profile_allergens=owner_part.allergens,
            dish_veg_type=dish.veg_type,
            dish_jain_friendly=dish.jain_friendly,
            dish_allergens=dish.allergens,
            restaurant_is_open=dish_rest.is_open,
            dish_is_available=dish.is_available,
        )
        line_total = compute_line_total(dish.price, gi.quantity)
        subtotals_by_part[owner_part.id] += line_total
        line_pairs.append((dish.price, gi.quantity))
        if reasons:
            warnings.append(f"{owner_part.display_name}'s {dish.name}: {', '.join(reasons)}")
        items_out.append(
            GroupItemOut(
                id=gi.id,
                participant_id=owner_part.id,
                participant_name=owner_part.display_name,
                dish_id=dish.id,
                dish_name=dish.name,
                concept_id=dish.concept_id,
                unit_price=dish.price,
                quantity=gi.quantity,
                line_total=line_total,
                veg_type=dish.veg_type,
                jain_friendly=dish.jain_friendly,
                allergens=list(dish.allergens),
                image_url=f"/images/web/{ont.image_slug}.webp",
                image_alt=f"Illustrative photo of {ont.canonical_name}",
                eligible=len(reasons) == 0,
                blocked_reasons=reasons,
            )
        )

    parts_out: list[GroupParticipantOut] = []
    for p in active_parts:
        sub = subtotals_by_part.get(p.id, 0)
        b_status = None
        if grp.per_person_budget is not None:
            b_status = (
                f"Over by ₹{sub - grp.per_person_budget}"
                if sub > grp.per_person_budget
                else f"Within ₹{grp.per_person_budget} (₹{grp.per_person_budget - sub} left)"
            )
        parts_out.append(
            GroupParticipantOut(
                id=p.id,
                display_name=p.display_name,
                diet=p.diet,  # type: ignore[arg-type]
                allergens=list(p.allergens),  # type: ignore[arg-type]
                role=p.role,  # type: ignore[arg-type]
                status=p.status,  # type: ignore[arg-type]
                subtotal=sub,
                budget_status=b_status,
                joined_at=p.joined_at,
            )
        )

    subtotal, total, _ = compute_cart_totals(line_pairs)
    return GroupStateOut(
        id=grp.id,
        title=grp.title,
        status=grp.status,
        version=grp.version,
        restaurant=rest_out,
        expires_at=grp.expires_at,
        per_person_budget=grp.per_person_budget,
        budget_split_note=BUDGET_SPLIT_NOTE,
        subtotal=subtotal,
        total=total,
        active_confirmation_id=grp.active_confirmation_id,
        placed_order_id=grp.placed_order_id,
        my_participant_id=actor.id,
        my_role=actor.role,  # type: ignore[arg-type]
        participants=parts_out,
        items=items_out,
        warnings=list(dict.fromkeys(warnings)),
    )


async def create_group(
    db: AsyncSession,
    owner_user: User,
    owner_profile: Profile,
    settings: Settings,
    payload: CreateGroupRequest,
) -> CreateGroupResponse:
    """Create an owner-managed group session with a random expiring invite link."""
    if payload.restaurant_id:
        rest = (
            await db.execute(select(Restaurant).where(Restaurant.id == payload.restaurant_id))
        ).scalar_one_or_none()
        if rest is None:
            raise AppError(404, "RESTAURANT_NOT_FOUND", "Restaurant not found.")
        if not rest.is_open:
            raise AppError(422, "RESTAURANT_CLOSED", f"{rest.name} is currently closed.")

    raw_invite = f"grp_{secrets.token_urlsafe(24)}"
    now = datetime.now(timezone.utc)
    grp = Group(
        id=uuid.uuid4(),
        title=payload.title.strip(),
        owner_user_id=owner_user.id,
        invite_token_hash=hash_token(raw_invite),
        restaurant_id=payload.restaurant_id,
        status="OPEN",
        version=1,
        max_participants=settings.group_max_participants,
        per_person_budget=payload.per_person_budget,
        expires_at=now + timedelta(minutes=payload.expires_in_minutes),
    )
    owner_name = (owner_user.email.split("@", 1)[0] if owner_user.email else "Host")[:48]
    owner_part = GroupParticipant(
        id=uuid.uuid4(),
        group_id=grp.id,
        user_id=owner_user.id,
        token_hash=None,
        display_name=owner_name,
        diet=owner_profile.diet,
        allergens=list(owner_profile.allergens),
        role="owner",
        status="ACTIVE",
    )
    db.add(grp)
    db.add(owner_part)
    await db.commit()
    state = await _build_group_state(db, grp, owner_part, settings)
    return CreateGroupResponse(group=state, invite_token=raw_invite, invite_path=f"/g/{raw_invite}")


async def list_my_groups(
    db: AsyncSession,
    user: User,
    settings: Settings,
) -> list[GroupListItemOut]:
    """List groups where authenticated user is owner or active participant."""
    rows = (
        await db.execute(
            select(Group, GroupParticipant)
            .join(GroupParticipant, GroupParticipant.group_id == Group.id)
            .where(
                GroupParticipant.user_id == user.id,
                GroupParticipant.status == "ACTIVE",
            )
            .order_by(desc(Group.created_at))
            .limit(30)
        )
    ).all()

    now = datetime.now(timezone.utc)
    out: list[GroupListItemOut] = []
    dirty = False
    for grp, part in rows:
        if grp.status in ("OPEN", "PREVIEWED") and now >= grp.expires_at:
            grp.status = "EXPIRED"
            dirty = True
        rest_name = None
        if grp.restaurant_id:
            rest_name = (
                await db.execute(select(Restaurant.name).where(Restaurant.id == grp.restaurant_id))
            ).scalar_one_or_none()
        active_cnt = len(
            (
                await db.execute(
                    select(GroupParticipant.id).where(
                        GroupParticipant.group_id == grp.id,
                        GroupParticipant.status == "ACTIVE",
                    )
                )
            ).all()
        )
        item_rows = (
            await db.execute(
                select(Dish.price, GroupItem.quantity)
                .join(Dish, Dish.id == GroupItem.dish_id)
                .where(GroupItem.group_id == grp.id)
            )
        ).all()
        _, total, _ = compute_cart_totals([(p, q) for p, q in item_rows])
        out.append(
            GroupListItemOut(
                id=grp.id,
                title=grp.title,
                status=grp.status,
                restaurant_name=rest_name,
                participant_count=active_cnt,
                total=total,
                expires_at=grp.expires_at,
                my_role=part.role,  # type: ignore[arg-type]
            )
        )
    if dirty:
        await db.commit()
    return out


async def join_group_by_invite(
    db: AsyncSession,
    invite_token: str,
    payload: JoinGroupRequest,
    *,
    current_user: User | None,
    settings: Settings,
) -> JoinGroupResponse:
    """Join an open unexpired group via its invite token, returning a scoped participant bearer secret."""
    inv_hash = hash_token(invite_token.strip())
    grp = (
        await db.execute(
            select(Group).where(Group.invite_token_hash == inv_hash).with_for_update()
        )
    ).scalar_one_or_none()
    if grp is None:
        raise AppError(404, "INVITE_INVALID", "This group invite link is invalid or does not exist.")

    now = datetime.now(timezone.utc)
    if grp.status in ("OPEN", "PREVIEWED") and now >= grp.expires_at:
        grp.status = "EXPIRED"
        grp.active_confirmation_id = None
        await _revoke_group_confirmations(db, grp.id, reason="group_expired")
        await db.commit()

    if grp.status not in ("OPEN", "PREVIEWED"):
        raise AppError(
            410,
            "GROUP_CLOSED",
            f"This group invite is no longer open (status: {grp.status}).",
        )

    # Check if authenticated user is already an active participant
    if current_user is not None:
        existing_user_part = (
            await db.execute(
                select(GroupParticipant).where(
                    GroupParticipant.group_id == grp.id,
                    GroupParticipant.user_id == current_user.id,
                )
            )
        ).scalar_one_or_none()
        if existing_user_part is not None:
            if existing_user_part.status == "REMOVED":
                raise AppError(403, "PARTICIPANT_REMOVED", "You were removed from this group by the owner.")
            raw_ptok = f"twg_gp_{secrets.token_urlsafe(24)}"
            existing_user_part.token_hash = hash_token(raw_ptok)
            await db.commit()
            state = await _build_group_state(db, grp, existing_user_part, settings)
            return JoinGroupResponse(group=state, participant_token=raw_ptok)

    active_count = len(
        (
            await db.execute(
                select(GroupParticipant.id).where(
                    GroupParticipant.group_id == grp.id,
                    GroupParticipant.status == "ACTIVE",
                )
            )
        ).all()
    )
    if active_count >= grp.max_participants:
        raise AppError(409, "GROUP_FULL", f"Group already has {grp.max_participants} participants.")

    raw_ptok = f"twg_gp_{secrets.token_urlsafe(24)}"
    guest = GroupParticipant(
        id=uuid.uuid4(),
        group_id=grp.id,
        user_id=current_user.id if current_user else None,
        token_hash=hash_token(raw_ptok),
        display_name=payload.display_name,
        diet=payload.diet,
        allergens=sorted(set(payload.allergens) & ALLERGENS),
        role="guest",
        status="ACTIVE",
    )
    db.add(guest)
    await db.commit()
    state = await _build_group_state(db, grp, guest, settings)
    return JoinGroupResponse(group=state, participant_token=raw_ptok)


async def resolve_group_actor(
    db: AsyncSession,
    group_id: uuid.UUID,
    *,
    current_user: User | None,
    raw_participant_token: str | None,
) -> tuple[Group, GroupParticipant]:
    """Authenticate caller against a group session via user session OR scoped guest token."""
    grp = (await db.execute(select(Group).where(Group.id == group_id))).scalar_one_or_none()
    if grp is None:
        raise AppError(404, "GROUP_NOT_FOUND", "Group order session not found.")

    part: GroupParticipant | None = None
    if raw_participant_token:
        tok_hash = hash_token(raw_participant_token.strip())
        part = (
            await db.execute(
                select(GroupParticipant).where(
                    GroupParticipant.group_id == grp.id,
                    GroupParticipant.token_hash == tok_hash,
                )
            )
        ).scalar_one_or_none()

    if part is None and current_user is not None:
        part = (
            await db.execute(
                select(GroupParticipant).where(
                    GroupParticipant.group_id == grp.id,
                    GroupParticipant.user_id == current_user.id,
                )
            )
        ).scalar_one_or_none()

    if part is None:
        raise AppError(403, "GROUP_ACCESS_DENIED", "You do not have access to this group session.")
    if part.status != "ACTIVE":
        raise AppError(403, "PARTICIPANT_REMOVED", "Your access to this group was removed by the host.")
    return grp, part


async def get_group_state(
    db: AsyncSession,
    group_id: uuid.UUID,
    actor: GroupParticipant,
    settings: Settings,
) -> GroupStateOut:
    grp = await _lock_group(db, group_id)
    return await _build_group_state(db, grp, actor, settings)


async def mutate_group_item(
    db: AsyncSession,
    group_id: uuid.UUID,
    actor: GroupParticipant,
    payload: GroupItemMutationRequest,
    settings: Settings,
) -> GroupStateOut:
    """Allow active participant to modify ONLY their own food lines under their own restrictions."""
    grp = await _lock_group(db, group_id)
    if grp.status not in ("OPEN", "PREVIEWED"):
        raise AppError(409, "GROUP_LOCKED", f"Group session is {grp.status} and cannot be edited.")

    existing = (
        await db.execute(
            select(GroupItem).where(
                GroupItem.group_id == grp.id,
                GroupItem.participant_id == actor.id,
                GroupItem.dish_id == payload.dish_id,
            )
        )
    ).scalar_one_or_none()

    if payload.mode == "set" and payload.quantity == 0:
        if existing is not None:
            await db.delete(existing)
            await db.flush()
        remaining = len(
            (
                await db.execute(select(GroupItem.id).where(GroupItem.group_id == grp.id))
            ).all()
        )
        if remaining == 0:
            grp.restaurant_id = None
        grp.version += 1
        grp.status = "OPEN"
        grp.active_confirmation_id = None
        await _revoke_group_confirmations(db, grp.id, reason="group_late_edit")
        await db.commit()
        return await _build_group_state(db, grp, actor, settings)

    if payload.quantity <= 0:
        raise AppError(422, "INVALID_QUANTITY", "Quantity must be between 1 and 50 when adding.")

    dish_row = (
        await db.execute(
            select(Dish, Restaurant)
            .join(Restaurant, Restaurant.id == Dish.restaurant_id)
            .where(Dish.id == payload.dish_id)
        )
    ).first()
    if dish_row is None:
        raise AppError(404, "DISH_NOT_FOUND", "Dish not found.")
    dish, rest = dish_row

    if grp.restaurant_id and grp.restaurant_id != rest.id:
        cur_rest_name = (
            await db.execute(select(Restaurant.name).where(Restaurant.id == grp.restaurant_id))
        ).scalar_one_or_none() or grp.restaurant_id
        raise AppError(
            409,
            "CART_CONFLICT",
            f"This group order is locked to {cur_rest_name}. Guests cannot switch restaurants.",
            details={
                "current_restaurant": {"id": grp.restaurant_id, "name": cur_rest_name},
                "incoming_restaurant": {"id": rest.id, "name": rest.name},
            },
        )

    reasons = blocked_reasons(
        diet=actor.diet,
        profile_allergens=actor.allergens,
        dish_veg_type=dish.veg_type,
        dish_jain_friendly=dish.jain_friendly,
        dish_allergens=dish.allergens,
        restaurant_is_open=rest.is_open,
        dish_is_available=dish.is_available,
    )
    if reasons:
        code = (
            "RESTAURANT_CLOSED"
            if "RESTAURANT_CLOSED" in reasons
            else "DISH_UNAVAILABLE"
            if "DISH_UNAVAILABLE" in reasons
            else "DIET_BLOCKED"
            if "DIET_BLOCKED" in reasons
            else "ALLERGEN_BLOCKED"
        )
        raise AppError(
            422,
            code,
            f"Blocked for {actor.display_name} ({', '.join(reasons)}): {dish.name}",
            details={"blocked_reasons": reasons},
        )

    new_qty = payload.quantity if payload.mode == "set" else ((existing.quantity if existing else 0) + payload.quantity)
    if new_qty > 50:
        raise AppError(422, "INVALID_QUANTITY", "Quantity per item cannot exceed 50.")

    if grp.restaurant_id is None:
        grp.restaurant_id = rest.id
    if existing is None:
        db.add(
            GroupItem(
                id=uuid.uuid4(),
                group_id=grp.id,
                participant_id=actor.id,
                dish_id=dish.id,
                quantity=new_qty,
            )
        )
    else:
        existing.quantity = new_qty

    grp.version += 1
    grp.status = "OPEN"
    grp.active_confirmation_id = None
    await _revoke_group_confirmations(db, grp.id, reason="group_late_edit")
    await db.commit()
    return await _build_group_state(db, grp, actor, settings)


async def remove_group_participant(
    db: AsyncSession,
    group_id: uuid.UUID,
    owner_actor: GroupParticipant,
    target_participant_id: uuid.UUID,
    settings: Settings,
) -> GroupStateOut:
    """Owner removes a participant, strips their lines, and invalidates active group previews."""
    if owner_actor.role != "owner":
        raise AppError(403, "OWNER_ONLY", "Only the group host can remove participants.")
    grp = await _lock_group(db, group_id)
    if grp.status == "PLACED":
        raise AppError(409, "GROUP_LOCKED", "Group order has already been placed.")

    target = (
        await db.execute(
            select(GroupParticipant).where(
                GroupParticipant.id == target_participant_id,
                GroupParticipant.group_id == grp.id,
                GroupParticipant.status == "ACTIVE",
            )
        )
    ).scalar_one_or_none()
    if target is None:
        raise AppError(404, "PARTICIPANT_NOT_FOUND", "Active participant not found.")
    if target.role == "owner":
        raise AppError(422, "INVALID_ACTION", "Host cannot be removed; close/cancel the group instead.")

    target.status = "REMOVED"
    target.removed_at = datetime.now(timezone.utc)
    # Keep token_hash intact so resolve_group_actor identifies the removed guest and returns PARTICIPANT_REMOVED (403)
    await db.execute(
        delete(GroupItem).where(
            GroupItem.group_id == grp.id,
            GroupItem.participant_id == target.id,
        )
    )
    remaining = len(
        (await db.execute(select(GroupItem.id).where(GroupItem.group_id == grp.id))).all()
    )
    if remaining == 0:
        grp.restaurant_id = None
    grp.version += 1
    grp.status = "OPEN"
    grp.active_confirmation_id = None
    await _revoke_group_confirmations(db, grp.id, reason="participant_removed")
    await db.commit()
    return await _build_group_state(db, grp, owner_actor, settings)


async def close_group(
    db: AsyncSession,
    group_id: uuid.UUID,
    owner_actor: GroupParticipant,
    settings: Settings,
) -> GroupStateOut:
    """Host leaves/closes the group -> marks EXPIRED and revokes previews (never auto-places)."""
    if owner_actor.role != "owner":
        raise AppError(403, "OWNER_ONLY", "Only the group host can close this group.")
    grp = await _lock_group(db, group_id)
    if grp.status == "PLACED":
        raise AppError(409, "GROUP_LOCKED", "Group order has already been placed.")

    grp.status = "EXPIRED"
    grp.active_confirmation_id = None
    await _revoke_group_confirmations(db, grp.id, reason="owner_closed_group")
    await db.commit()
    return await _build_group_state(db, grp, owner_actor, settings)


async def preview_group_order(
    db: AsyncSession,
    group_id: uuid.UUID,
    owner_actor: GroupParticipant,
    owner_user: User | None,
    owner_profile: Profile | None,
    settings: Settings,
) -> OrderPreviewResponse:
    """Owner-only group preview validating every participant's dietary/allergen rules."""
    if owner_actor.role != "owner" or owner_user is None or owner_profile is None:
        raise AppError(403, "OWNER_ONLY", "Only the group host can preview and place the group order.")

    grp = await _lock_group(db, group_id)
    if grp.status not in ("OPEN", "PREVIEWED"):
        raise AppError(409, "GROUP_LOCKED", f"Group session is {grp.status} and cannot be previewed.")

    state = await _build_group_state(db, grp, owner_actor, settings)
    if not state.items or state.restaurant is None:
        raise AppError(422, "CART_EMPTY", "Cannot preview empty group order.")
    if not state.restaurant.is_open:
        raise AppError(422, "RESTAURANT_CLOSED", f"{state.restaurant.name} is currently closed.")

    blocked = [it for it in state.items if not it.eligible]
    if blocked:
        raise AppError(
            422,
            "POLICY_BLOCKED",
            f"Blocked items in group order: {'; '.join(state.warnings)}",
            details={"blocked_items": [it.dish_id for it in blocked]},
        )

    await _revoke_group_confirmations(db, grp.id, reason="superseded_by_new_group_preview")

    item_rows = (
        await db.execute(
            select(GroupItem, GroupParticipant, Dish, Restaurant, FoodOntology)
            .join(GroupParticipant, GroupParticipant.id == GroupItem.participant_id)
            .join(Dish, Dish.id == GroupItem.dish_id)
            .join(Restaurant, Restaurant.id == Dish.restaurant_id)
            .join(FoodOntology, FoodOntology.concept_id == Dish.concept_id)
            .where(GroupItem.group_id == grp.id, GroupParticipant.status == "ACTIVE")
            .order_by(GroupItem.dish_id, GroupParticipant.id)
        )
    ).all()

    rest: Restaurant = item_rows[0][3]
    addr_snapshot, ref_lat, ref_lng, eta_basis = await resolve_delivery_coordinates(
        db, owner_profile, rest.city
    )
    max_prep = max(int(d.prep_minutes) for _, _, d, _, _ in item_rows)
    eta_minutes = calculate_eta_minutes(
        max_prep,
        ref_lat,
        ref_lng,
        float(rest.lat),
        float(rest.lng),
        speed_kmh=settings.eta_speed_kmh,
    )

    snapshot_items: list[dict] = []
    preview_items: list[CartItemOut] = []
    for gi, gp, dish, _, ont in item_rows:
        snapshot_items.append(
            {
                "participant_id": str(gp.id),
                "participant_name": gp.display_name,
                "participant_diet": gp.diet,
                "participant_allergens": list(gp.allergens),
                "dish_id": dish.id,
                "dish_name": f"{dish.name} ({gp.display_name})",
                "raw_dish_name": dish.name,
                "concept_id": dish.concept_id,
                "unit_price": dish.price,
                "quantity": gi.quantity,
                "line_total": compute_line_total(dish.price, gi.quantity),
                "veg_type": dish.veg_type,
                "jain_friendly": dish.jain_friendly,
                "is_available": dish.is_available,
                "allergens": list(dish.allergens),
                "prep_minutes": dish.prep_minutes,
            }
        )
        preview_items.append(
            CartItemOut(
                dish_id=dish.id,
                name=f"{dish.name} — {gp.display_name}",
                variant_label=dish.variant_label,
                concept_id=dish.concept_id,
                unit_price=dish.price,
                quantity=gi.quantity,
                line_total=compute_line_total(dish.price, gi.quantity),
                veg_type=dish.veg_type,  # type: ignore[arg-type]
                jain_friendly=dish.jain_friendly,
                allergens=list(dish.allergens),
                is_available=dish.is_available,
                image_url=f"/images/web/{ont.image_slug}.webp",
                image_alt=f"Illustrative photo of {ont.canonical_name}",
                eligible=True,
                blocked_reasons=[],
            )
        )

    union_allergens = sorted({alg for gp in state.participants for alg in gp.allergens})
    snapshot_hash = compute_snapshot_hash(
        user_id=str(owner_user.id),
        restaurant_id=rest.id,
        restaurant_is_open=rest.is_open,
        items=snapshot_items,
        address_snapshot=addr_snapshot,
        effective_diet=owner_profile.diet,
        excluded_allergens=union_allergens,
        max_total=None,
    )

    requires_ack: list[str] = []
    if state.total > owner_profile.budget:
        requires_ack.append("over_budget")
    if state.total > HIGH_VALUE_THRESHOLD_INR:
        requires_ack.append("high_value")

    now = datetime.now(timezone.utc)
    expires_at = now + timedelta(seconds=settings.order_confirmation_ttl_seconds)
    conf_id = f"gcnf_{secrets.token_urlsafe(24)}"
    conf = Confirmation(
        id=conf_id,
        user_id=owner_user.id,
        cart_id=None,
        group_id=grp.id,
        cart_version=grp.version,
        restaurant_id=rest.id,
        items_snapshot=snapshot_items,
        snapshot_hash=snapshot_hash,
        subtotal=state.subtotal,
        total=state.total,
        eta_minutes=eta_minutes,
        eta_basis=eta_basis,
        address_snapshot=addr_snapshot,
        requires_ack=requires_ack,
        expires_at=expires_at,
    )
    db.add(conf)
    grp.active_confirmation_id = conf.id
    grp.status = "PREVIEWED"
    await db.commit()

    return OrderPreviewResponse(
        valid=True,
        confirmation_id=conf.id,
        expires_at=expires_at,
        cart_version=grp.version,
        snapshot_hash=snapshot_hash,
        restaurant=state.restaurant,
        items=preview_items,
        subtotal=state.subtotal,
        total=state.total,
        eta_minutes=eta_minutes,
        eta_basis=eta_basis,
        address_summary=addr_snapshot,
        diet_allergen_summary={
            "effective_diet": f"per-participant ({', '.join(sorted({p.diet for p in state.participants}))})",
            "profile_allergens": list(owner_profile.allergens),
            "order_exclude_allergens": union_allergens,
        },
        cross_contact_warning=CROSS_CONTACT_WARNING,
        requires_ack=requires_ack,
        warnings=([state.restaurant.hours_warning] if state.restaurant.hours_warning else []) + [BUDGET_SPLIT_NOTE],
    )


async def place_group_order(
    db: AsyncSession,
    group_id: uuid.UUID,
    owner_actor: GroupParticipant,
    owner_user: User | None,
    owner_profile: Profile | None,
    settings: Settings,
    payload: GroupPlaceOrderRequest,
) -> tuple[OrderOut, bool]:
    """Owner-only atomic group order placement preserving participant attribution & lifecycle simulation."""
    if owner_actor.role != "owner" or owner_user is None or owner_profile is None:
        raise AppError(403, "OWNER_ONLY", "Only the group host can place the group order.")

    # Idempotency check
    existing_idem = (
        await db.execute(
            select(Order)
            .options(selectinload(Order.items), selectinload(Order.events))
            .where(Order.user_id == owner_user.id, Order.idempotency_key == payload.idempotency_key)
        )
    ).scalar_one_or_none()
    if existing_idem is not None:
        return _order_to_out(existing_idem), False

    grp = await _lock_group(db, group_id)
    if grp.status == "EXPIRED":
        raise AppError(409, "GROUP_EXPIRED", "This group order session has expired.")

    conf = (
        await db.execute(
            select(Confirmation)
            .where(
                Confirmation.id == payload.confirmation_id,
                Confirmation.group_id == grp.id,
                Confirmation.user_id == owner_user.id,
            )
            .with_for_update()
        )
    ).scalar_one_or_none()
    if conf is None:
        raise AppError(404, "CONFIRMATION_NOT_FOUND", "Group confirmation not found.")

    if conf.used_at is not None and conf.order_id is not None:
        existing = await _load_order(db, conf.order_id, owner_user.id)
        if existing is not None:
            raise AppError(
                409,
                "CONFIRMATION_USED",
                "This confirmation has already placed an order.",
                details={"order_id": str(existing.id), "order_number": existing.order_number},
            )

    now = datetime.now(timezone.utc)
    if conf.revoked_at is not None or conf.cart_version != grp.version:
        raise AppError(
            409,
            "CONFIRMATION_STALE",
            "Group members or items changed after your last preview. Refresh preview before placing.",
        )
    if now >= conf.expires_at:
        raise AppError(409, "CONFIRMATION_EXPIRED", "Group preview expired. Generate a fresh preview.")

    missing_ack = [code for code in conf.requires_ack if code not in set(payload.acknowledge)]
    if missing_ack:
        raise AppError(
            422,
            "CONFIRMATION_ACK_REQUIRED",
            f"Explicit acknowledgement required for: {', '.join(missing_ack)}.",
            details={"requires_ack": missing_ack},
        )

    item_rows = (
        await db.execute(
            select(GroupItem, GroupParticipant, Dish, Restaurant)
            .join(GroupParticipant, GroupParticipant.id == GroupItem.participant_id)
            .join(Dish, Dish.id == GroupItem.dish_id)
            .join(Restaurant, Restaurant.id == Dish.restaurant_id)
            .where(GroupItem.group_id == grp.id, GroupParticipant.status == "ACTIVE")
            .order_by(GroupItem.dish_id, GroupParticipant.id)
        )
    ).all()
    if not item_rows:
        raise AppError(422, "CART_EMPTY", "Group cart is empty.")

    rest: Restaurant = item_rows[0][3]
    if not rest.is_open:
        raise AppError(422, "RESTAURANT_CLOSED", f"{rest.name} is now closed.")

    live_items: list[dict] = []
    all_part_allergens: set[str] = set(owner_profile.allergens)
    for gi, gp, dish, dish_rest in item_rows:
        reasons = blocked_reasons(
            diet=gp.diet,
            profile_allergens=gp.allergens,
            dish_veg_type=dish.veg_type,
            dish_jain_friendly=dish.jain_friendly,
            dish_allergens=dish.allergens,
            restaurant_is_open=dish_rest.is_open,
            dish_is_available=dish.is_available,
        )
        if reasons:
            raise AppError(
                422,
                "POLICY_BLOCKED",
                f"Blocked for {gp.display_name}: {dish.name} ({', '.join(reasons)})",
            )
        all_part_allergens.update(gp.allergens)
        live_items.append(
            {
                "participant_id": str(gp.id),
                "participant_name": gp.display_name,
                "participant_diet": gp.diet,
                "participant_allergens": list(gp.allergens),
                "dish_id": dish.id,
                "dish_name": f"{dish.name} ({gp.display_name})",
                "raw_dish_name": dish.name,
                "concept_id": dish.concept_id,
                "unit_price": dish.price,
                "quantity": gi.quantity,
                "line_total": compute_line_total(dish.price, gi.quantity),
                "veg_type": dish.veg_type,
                "jain_friendly": dish.jain_friendly,
                "is_available": dish.is_available,
                "allergens": list(dish.allergens),
                "prep_minutes": dish.prep_minutes,
            }
        )

    addr_snapshot, ref_lat, ref_lng, eta_basis = await resolve_delivery_coordinates(
        db, owner_profile, rest.city
    )
    all_active_parts = (
        await db.execute(
            select(GroupParticipant).where(
                GroupParticipant.group_id == grp.id,
                GroupParticipant.status == "ACTIVE",
            )
        )
    ).scalars().all()
    union_allergens = sorted({alg for gp in all_active_parts for alg in gp.allergens})

    live_hash = compute_snapshot_hash(
        user_id=str(owner_user.id),
        restaurant_id=rest.id,
        restaurant_is_open=rest.is_open,
        items=live_items,
        address_snapshot=addr_snapshot,
        effective_diet=owner_profile.diet,
        excluded_allergens=union_allergens,
        max_total=None,
    )
    if live_hash != conf.snapshot_hash:
        conf.revoked_at = now
        conf.revoke_reason = "group_snapshot_mismatch"
        await db.commit()
        raise AppError(
            409,
            "CONFIRMATION_STALE",
            "Group items, pricing, availability, or host address changed since preview.",
        )

    new_order_id = uuid.uuid4()
    claimed = (
        await db.execute(
            update(Confirmation)
            .where(
                Confirmation.id == conf.id,
                Confirmation.group_id == grp.id,
                Confirmation.user_id == owner_user.id,
                Confirmation.used_at.is_(None),
                Confirmation.revoked_at.is_(None),
                Confirmation.expires_at > now,
                Confirmation.cart_version == grp.version,
            )
            .values(used_at=now, order_id=new_order_id)
            .returning(Confirmation.id)
        )
    ).scalar_one_or_none()
    if claimed is None:
        raise AppError(409, "CONFIRMATION_USED", "Group confirmation could not be claimed; preview again.")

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

    awaiting_approval = bool(owner_profile.require_app_approval)
    order = Order(
        id=new_order_id,
        order_number=order_number,
        user_id=owner_user.id,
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
                id=uuid.uuid4(),
                order_id=order.id,
                dish_id=it["dish_id"],
                dish_name=it["raw_dish_name"],
                concept_id=it["concept_id"],
                unit_price=it["unit_price"],
                quantity=it["quantity"],
                line_total=it["line_total"],
                veg_type=it["veg_type"],
                allergens=list(it["allergens"]),
                participant_name=it["participant_name"],
            )
        )
    db.add(
        OrderEvent(
            id=uuid.uuid4(),
            order_id=order.id,
            status="PLACED",
            occurred_at=now,
            note=f"Group order '{grp.title}' placed (simulated).",
        )
    )
    grp.status = "PLACED"
    grp.placed_order_id = order.id
    grp.active_confirmation_id = None
    await db.commit()

    created_order = await _load_order(db, order.id, owner_user.id)
    assert created_order is not None
    return _order_to_out(created_order), True
