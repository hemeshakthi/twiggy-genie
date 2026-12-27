"""Genie conversational orchestrator: Guard A -> QueryIntent -> merge -> safe tools -> approval."""

from __future__ import annotations

import json
import re
import time
import uuid
from datetime import datetime
from typing import Any, AsyncIterator
from zoneinfo import ZoneInfo

from sqlalchemy import delete, func, select, text
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.agent.llm_adapter import GeminiAdapter
from app.core.config import Settings
from app.core.errors import AppError
from app.core.rate_limit import enforce_rate_limit
from app.intelligence.context_resolver import EffectiveConstraints, merge_context
from app.intelligence.intent_parser import (
    _match_concepts_from_ontology,
    extract_food_phrase,
    parse_intent_deterministic,
    parse_intent_with_llm,
)
from app.intelligence.restriction_guard import (
    detect_hinglish,
    detect_tamil_english,
    run_restriction_guard,
)
from app.models.catalogue import Dish, FoodOntology, Restaurant
from app.models.chat import Conversation, Message
from app.models.commerce import Cart, Confirmation
from app.models.users import Profile, User
from app.schemas.chat import ChatMessageOut, ChatSendRequest, ConversationStateOut
from app.schemas.commerce import CartItemRequest, OrderPreviewRequest, PlaceOrderRequest
from app.services.cart_service import revoke_active_confirmations, update_cart_item, view_cart
from app.services.confirmation_service import preview_order
from app.services.memory_service import list_memories, load_memory_into_cart
from app.services.order_service import cancel_order, list_orders, place_order
from app.services.search_service import get_restaurant_menu, search_dishes

IST = ZoneInfo("Asia/Kolkata")

_ORDINAL_MAP = {
    "first": 0,
    "1st": 0,
    "pehla": 0,
    "pehle wala": 0,
    "second": 1,
    "2nd": 1,
    "doosra": 1,
    "third": 2,
    "3rd": 2,
    "fourth": 3,
    "4th": 3,
    "fifth": 4,
    "5th": 4,
}
_AFFIRMATIVE_RE = re.compile(
    r"^\s*(?:yes|yep|yeah|ok|okay|confirm|place\s+(?:the\s+)?order|go\s+ahead|approve|order\s+it|ok\s+confirm|acknowledge|"
    r"haan|ha|haan\s+kar\s+do|kar\s+do|theek\s+hai|thik\s+hai|pakka)\s*[.!]*$",
    re.IGNORECASE,
)
_CANCEL_PENDING_RE = re.compile(
    r"\b(?:don'?t\s+order\s+yet|do\s+not\s+order\s+yet|not\s+yet|cancel\s+preview|wait|"
    r"abhi\s+nahi|ruko|mat\s+karo)\b",
    re.IGNORECASE,
)
_SIMPLE_BROWSE_STOPWORDS = frozenset({"please", "plz", "pls", "show", "find", "me", "some", "give", "want", "dikhao", "batao"})


def sse_line(event: str, data: dict[str, Any]) -> str:
    """Format a canonical SSE frame."""
    return f"event: {event}\ndata: {json.dumps(data, default=str)}\n\n"


async def enforce_chat_quotas(
    db: AsyncSession,
    *,
    user: User,
    ip: str,
    settings: Settings,
    text_len: int,
) -> None:
    """Enforce message length, hourly user/IP limits, and daily user cap on `/api/chat`."""
    if text_len > settings.chat_max_message_chars:
        raise AppError(
            422,
            "INVALID_INPUT",
            f"Message exceeds maximum allowed length of {settings.chat_max_message_chars} characters.",
            field="text",
        )
    if user.is_eval:
        return

    await enforce_rate_limit(
        db,
        scope="chat_user",
        subject=f"u:{user.id}",
        limit=settings.chat_rate_limit_per_user_hour,
        window_seconds=3600,
    )
    await enforce_rate_limit(
        db,
        scope="chat_ip",
        subject=f"ip:{ip}",
        limit=settings.chat_rate_limit_per_ip_hour,
        window_seconds=3600,
    )

    day_ist = datetime.now(IST).date()
    daily_count = (
        await db.execute(
            text(
                """
                INSERT INTO chat_usage_counters (user_id, day_ist, count)
                VALUES (:uid, :day_ist, 1)
                ON CONFLICT (user_id, day_ist)
                DO UPDATE SET count = chat_usage_counters.count + 1
                RETURNING count
                """
            ),
            {"uid": user.id, "day_ist": day_ist},
        )
    ).scalar_one()
    await db.commit()
    if daily_count > settings.chat_daily_cap_per_user:
        raise AppError(
            429,
            "RATE_LIMITED",
            f"Daily chat limit ({settings.chat_daily_cap_per_user}/day) reached. Browse, Search, Cart & Checkout remain available.",
            suggestion="Use Search & Cart directly or retry tomorrow.",
        )


async def get_or_create_conversation(db: AsyncSession, user_id: uuid.UUID) -> Conversation:
    """Fetch or lazily create the user's persistent Genie conversation."""
    await db.execute(
        pg_insert(Conversation)
        .values(
            id=uuid.uuid4(),
            user_id=user_id,
            state_json={},
            last_shown_dish_ids=[],
            active_constraints_json={},
        )
        .on_conflict_do_nothing(index_elements=["user_id"])
    )
    conv = (
        await db.execute(select(Conversation).where(Conversation.user_id == user_id))
    ).scalar_one()
    return conv


async def get_conversation_state(db: AsyncSession, user: User) -> ConversationStateOut:
    """Load persisted conversation messages and active state for UI reload."""
    conv = await get_or_create_conversation(db, user.id)
    await db.commit()
    msgs = (
        await db.execute(
            select(Message)
            .where(Message.conversation_id == conv.id)
            .order_by(Message.created_at)
        )
    ).scalars().all()
    return ConversationStateOut(
        conversation_id=conv.id,
        messages=[
            ChatMessageOut(
                id=m.id,
                role=m.role,  # type: ignore[arg-type]
                content=m.content,
                client_message_id=m.client_message_id,
                trace_events=list(m.trace_events_json or []),
                cards=list(m.cards_json or []),
                metadata=dict(m.metadata_json or {}),
                created_at=m.created_at,
            )
            for m in msgs
        ],
        pending_confirmation_id=conv.pending_confirmation_id,
        last_shown_dish_ids=list(conv.last_shown_dish_ids or []),
        active_constraints=dict(conv.active_constraints_json or {}),
    )


async def reset_conversation(db: AsyncSession, user: User) -> dict[str, Any]:
    """Reset chat history/state cleanly while preserving user profile, cart, and orders."""
    conv = await get_or_create_conversation(db, user.id)
    await db.execute(delete(Message).where(Message.conversation_id == conv.id))
    conv.state_json = {}
    conv.pending_confirmation_id = None
    conv.last_shown_dish_ids = []
    conv.active_constraints_json = {}
    revoked = await revoke_active_confirmations(db, user.id, reason="chat_reset")
    await db.commit()
    return {"ok": True, "conversation_id": str(conv.id), "preview_revoked": revoked}


def _resolve_ordinal_dish(refers_to: str | None, last_shown: list[dict[str, Any]]) -> dict[str, Any] | None:
    if not refers_to or not last_shown:
        return None
    low = refers_to.lower()
    if "last" in low:
        return last_shown[-1]
    for word, idx in _ORDINAL_MAP.items():
        if word in low:
            return last_shown[idx] if idx < len(last_shown) else None
    if low.strip() in ("it", "that one"):
        return last_shown[0]
    return None


def _needs_llm_for_turn(text: str, det, guard, req_food: str) -> bool:
    """Call Gemini ONLY when genuinely ambiguous or semantic NL understanding is needed."""
    low = text.lower().strip()
    if guard.ambiguities or guard.hard_refusal_reasons or guard.retract_allergens:
        return False
    if any(act in det.actions for act in ("track", "cancel", "view_cart", "preview", "remove", "set_quantity", "clarify")):
        return False
    if "swap" in det.actions:
        return not det.concept_ids and guard.max_spice is None and guard.min_spice is None
    if det.concept_ids:
        return False
    if det.cuisine or det.meal_period:
        return False
    words = [w for w in req_food.split() if w not in _SIMPLE_BROWSE_STOPWORDS]
    if not words:
        return False
    # Paraphrase / comparison / unknown concept queries use Gemini closed-list selector
    if re.search(r"\b(like|similar\s+to|instead|something|craving|mood|spicy|creamy|comfort|healthy|protein)\b", low):
        return True
    return len(words) >= 1 and not _match_concepts_from_ontology(low)


async def _sync_cart_constraints(
    db: AsyncSession,
    user_id: uuid.UUID,
    order_exclude_allergens: list[str],
    order_diet: str | None,
) -> None:
    cart = (await db.execute(select(Cart).where(Cart.user_id == user_id))).scalar_one_or_none()
    if cart is not None:
        cart.order_exclude_allergens = sorted(set(order_exclude_allergens))
        cart.order_diet_override = order_diet


async def stream_chat_turn(
    db: AsyncSession,
    *,
    user: User,
    profile: Profile,
    settings: Settings,
    payload: ChatSendRequest,
    client_ip: str,
    adapter: GeminiAdapter | None = None,
    enforce_quota: bool = False,
) -> AsyncIterator[str]:
    """Execute one Genie turn safely and yield real versioned SSE events."""
    if enforce_quota:
        await enforce_chat_quotas(
            db,
            user=user,
            ip=client_ip,
            settings=settings,
            text_len=len(payload.text),
        )

    conv = await get_or_create_conversation(db, user.id)
    await db.commit()

    # Duplicate client message_id dedupe -> replay persisted response without calling LLM/tools again
    existing_asst = (
        await db.execute(
            select(Message).where(
                Message.conversation_id == conv.id,
                Message.client_message_id == payload.message_id,
                Message.role == "assistant",
            )
        )
    ).scalar_one_or_none()
    if existing_asst is not None:
        yield sse_line(
            "message_start",
            {
                "conversation_id": str(conv.id),
                "message_id": str(existing_asst.id),
                "client_message_id": payload.message_id,
                "replayed": True,
            },
        )
        for tr in existing_asst.trace_events_json or []:
            yield sse_line(tr["event"], tr["data"])
        if existing_asst.cards_json:
            yield sse_line("cards", {"cards": existing_asst.cards_json})
        yield sse_line("text_delta", {"delta": existing_asst.content})
        yield sse_line("done", {"conversation_id": str(conv.id), "message_id": str(existing_asst.id), "replayed": True})
        return

    # Record user turn idempotently
    await db.execute(
        pg_insert(Message)
        .values(
            id=uuid.uuid4(),
            conversation_id=conv.id,
            user_id=user.id,
            client_message_id=payload.message_id,
            role="user",
            content=payload.text,
            metadata_json={"input_mode": payload.input_mode},
        )
        .on_conflict_do_nothing(
            index_elements=["conversation_id", "client_message_id", "role"],
            index_where=text("client_message_id IS NOT NULL"),
        )
    )
    await db.commit()

    asst_msg_id = uuid.uuid4()
    trace_log: list[dict[str, Any]] = []
    trace_seq = 0
    active_tool_traces: dict[str, list[tuple[str, float]]] = {}
    hinglish_mode = detect_hinglish(payload.text)
    tamil_mode = (not hinglish_mode) and detect_tamil_english(payload.text)
    cards_out: list[dict[str, Any]] = []
    meta_out: dict[str, Any] = {
        "llm_used": False,
        "llm_tokens": 0,
        "language": "hinglish" if hinglish_mode else ("tamil_english" if tamil_mode else "en"),
        "input_mode": payload.input_mode,
    }
    reply_parts: list[str] = []

    yield sse_line(
        "message_start",
        {
            "conversation_id": str(conv.id),
            "message_id": str(asst_msg_id),
            "client_message_id": payload.message_id,
            "replayed": False,
        },
    )

    def _rec_trace(event_name: str, data: dict[str, Any]) -> str:
        nonlocal trace_seq
        payload_data = dict(data)
        tool_name = str(payload_data.get("tool") or "tool")
        if event_name == "tool_start":
            trace_seq += 1
            tid = f"tr_{trace_seq}"
            payload_data.setdefault("trace_id", tid)
            active_tool_traces.setdefault(tool_name, []).append((tid, time.monotonic()))
        elif event_name == "tool_result":
            stack = active_tool_traces.get(tool_name)
            if stack:
                tid, started_mono = stack.pop()
                payload_data.setdefault("trace_id", tid)
                payload_data.setdefault("duration_ms", round((time.monotonic() - started_mono) * 1000.0, 1))
        trace_log.append({"event": event_name, "data": payload_data})
        return sse_line(event_name, payload_data)

    async def _finalize(reply_text: str, *, extra_event: tuple[str, dict[str, Any]] | None = None) -> AsyncIterator[str]:
        if extra_event is not None:
            ev_name, ev_data = extra_event
            if ev_name == "clarify":
                meta_out["clarify"] = True
            yield sse_line(ev_name, ev_data)
        if cards_out:
            yield sse_line("cards", {"cards": cards_out})
        yield sse_line("text_delta", {"delta": reply_text})

        asst_row = Message(
            id=asst_msg_id,
            conversation_id=conv.id,
            user_id=user.id,
            client_message_id=payload.message_id,
            role="assistant",
            content=reply_text,
            trace_events_json=trace_log,
            cards_json=cards_out,
            metadata_json=meta_out,
        )
        db.add(asst_row)
        await db.commit()
        yield sse_line(
            "done",
            {
                "conversation_id": str(conv.id),
                "message_id": str(asst_msg_id),
                "replayed": False,
            },
        )

    low = payload.text.strip().lower()
    state = dict(conv.state_json or {})
    constraints = dict(conv.active_constraints_json or {})
    order_excl_list: list[str] = list(constraints.get("order_exclude_allergens") or [])
    order_diet: str | None = constraints.get("order_diet")

    # 1. Pending GD2 allergen retraction repeat-back confirmation
    pending_retract = state.get("pending_retraction_allergen")
    if pending_retract:
        if _AFFIRMATIVE_RE.match(low):
            order_excl_list = [a for a in order_excl_list if a != pending_retract]
            constraints["order_exclude_allergens"] = order_excl_list
            state.pop("pending_retraction_allergen", None)
            conv.state_json = state
            conv.active_constraints_json = constraints
            conv.pending_confirmation_id = None
            await _sync_cart_constraints(db, user.id, order_excl_list, order_diet)
            await revoke_active_confirmations(db, user.id, reason="order_restriction_lifted")
            async for frame in _finalize(
                f"Confirmed — removed {pending_retract} from this order's exclusions (any previous preview was revoked)."
            ):
                yield frame
            return
        if re.match(r"^\s*(?:no|nope|keep|don'?t)\b", low):
            state.pop("pending_retraction_allergen", None)
            conv.state_json = state
            async for frame in _finalize(
                f"Okay, keeping {pending_retract} excluded for this order."
            ):
                yield frame
            return
        state.pop("pending_retraction_allergen", None)

    # 2. Don't order yet / cancel preview (C8)
    if conv.pending_confirmation_id and _CANCEL_PENDING_RE.search(low):
        conv.pending_confirmation_id = None
        state.pop("ack_prompted_for", None)
        conv.state_json = state
        await revoke_active_confirmations(db, user.id, reason="user_paused_checkout")
        async for frame in _finalize(
            "Got it — no order was placed. Your cart is still open if you want to make edits or review again."
        ):
            yield frame
        return

    # 3. Deterministic Approval Handler for pending preview (C6/C7, B2/B3 >2000 ack)
    if conv.pending_confirmation_id and _AFFIRMATIVE_RE.match(low):
        conf = (
            await db.execute(
                select(Confirmation).where(
                    Confirmation.id == conv.pending_confirmation_id,
                    Confirmation.user_id == user.id,
                )
            )
        ).scalar_one_or_none()
        if conf is None or conf.used_at is not None or conf.revoked_at is not None:
            conv.pending_confirmation_id = None
            state.pop("ack_prompted_for", None)
            conv.state_json = state
            async for frame in _finalize(
                "That order preview is no longer valid because your cart or details changed. Ask me to preview your cart again when ready."
            ):
                yield frame
            return

        # Require second explicit acknowledgement for >2000 or >profile budget previews (B2, B3)
        if conf.requires_ack and state.get("ack_prompted_for") != conf.id:
            state["ack_prompted_for"] = conf.id
            conv.state_json = state
            reasons_txt = ", ".join(conf.requires_ack)
            msg = (
                f"Before placing this order for ₹{conf.total}, explicit acknowledgement is required "
                f"({reasons_txt}). Reply 'yes' again to confirm placing this order."
            )
            async for frame in _finalize(
                msg,
                extra_event=(
                    "clarify",
                    {
                        "question": msg,
                        "requires_ack": list(conf.requires_ack),
                        "confirmation_id": conf.id,
                    },
                ),
            ):
                yield frame
            return

        yield _rec_trace("tool_start", {"tool": "place_order", "args": {"confirmation_id": conf.id}})
        try:
            order_out, _ = await place_order(
                db,
                user,
                profile,
                settings,
                PlaceOrderRequest(
                    confirmation_id=conf.id,
                    acknowledge=list(conf.requires_ack),
                    idempotency_key=f"chat_{conv.id}_{conf.id}",
                ),
            )
            conv.pending_confirmation_id = None
            state.pop("ack_prompted_for", None)
            conv.state_json = state
            yield _rec_trace(
                "tool_result",
                {"tool": "place_order", "ok": True, "summary": f"Placed {order_out.order_number} (₹{order_out.total})"},
            )
            cards_out.append({"type": "order", "order": order_out.model_dump(mode="json")})
            approval_note = (
                " Awaiting your in-app approval before kitchen preparation begins."
                if order_out.awaiting_app_approval
                else ""
            )
            async for frame in _finalize(
                f"Order {order_out.order_number} placed at {order_out.restaurant_name} for ₹{order_out.total} "
                f"(ETA {order_out.eta_minutes} min, {order_out.eta_basis}, simulated).{approval_note}"
            ):
                yield frame
            return
        except AppError as exc:
            conv.pending_confirmation_id = None
            state.pop("ack_prompted_for", None)
            conv.state_json = state
            yield _rec_trace("tool_result", {"tool": "place_order", "ok": False, "summary": exc.code})
            async for frame in _finalize(
                f"Could not place order ({exc.code}): {exc.message} Would you like me to re-preview your cart?"
            ):
                yield frame
            return

    # 4. Run Deterministic Guard A
    guard = run_restriction_guard(payload.text, profile_allergens=profile.allergens)

    if guard.hard_refusal_reasons:
        async for frame in _finalize(
            "Your saved profile allergies cannot be relaxed in chat. "
            + " ".join(guard.notes)
            + " You can still update your Profile settings directly if needed.",
            extra_event=("clarify", {"question": "Would you like to search dishes matching your active profile restrictions instead?"}),
        ):
            yield frame
        return

    if guard.retract_allergens:
        active_set = set(order_excl_list)
        target = next((a for a in sorted(guard.retract_allergens) if a in active_set), None)
        if target:
            state["pending_retraction_allergen"] = target
            conv.state_json = state
            q_txt = (
                f"Earlier you asked to avoid {target} for this order. "
                f"Please confirm: do you want to allow {target} for this order now?"
            )
            async for frame in _finalize(q_txt, extra_event=("clarify", {"question": q_txt})):
                yield frame
            return

    if guard.clarifying_questions:
        q_txt = guard.clarifying_questions[0]
        async for frame in _finalize(q_txt, extra_event=("clarify", {"question": q_txt})):
            yield frame
        return

    # 5. Deterministic Intent Parse (+ optional Gemini closed-list semantic parse ONLY when needed)
    det = parse_intent_deterministic(payload.text, guard)
    if "clarify" in det.actions:
        q_txt = (
            "Aap kis type ki dish, cuisine, spice level ya budget (jaise 'masala dosa 300 ke andar') dhoondh rahe hain?"
            if hinglish_mode
            else "What kind of dish, cuisine, spice level, or budget are you looking for?"
        )
        async for frame in _finalize(q_txt, extra_event=("clarify", {"question": q_txt})):
            yield frame
        return

    # S5: Verify named restaurant actually exists in our 120 real restaurants before tool planning
    if det.restaurant_query:
        matched_rest = (
            await db.execute(
                select(Restaurant.id, Restaurant.name, Restaurant.city, Restaurant.is_open)
                .where(func.lower(Restaurant.name).contains(det.restaurant_query.lower()))
                .limit(1)
            )
        ).first()
        if matched_rest is None:
            async for frame in _finalize(
                f"I couldn't find a restaurant named '{det.restaurant_query}' in our 120-restaurant catalogue."
            ):
                yield frame
            return

    food_phrase = extract_food_phrase(guard.cleaned_text)
    intent = det
    if _needs_llm_for_turn(payload.text, det, guard, food_phrase):
        use_adapter = adapter if adapter is not None else GeminiAdapter(settings=settings)
        intent, llm_meta = await parse_intent_with_llm(payload.text, guard, use_adapter)
        meta_out["llm_used"] = bool(llm_meta.get("used_llm"))
        meta_out["llm_tokens"] = int(llm_meta.get("tokens") or 0)
        if llm_meta.get("fallback") and not intent.concept_ids and not intent.cuisine and not intent.meal_period:
            # Honest LLM-down degradation (R2) while browsing/search/cart UI stays available
            err_msg = (
                "Conversational AI is temporarily unavailable; please use Search, Browse & Cart directly — "
                "all commerce actions continue working."
            )
            async for frame in _finalize(
                err_msg,
                extra_event=("error", {"code": "LLM_UNAVAILABLE", "message": err_msg}),
            ):
                yield frame
            return

    # 6. Merge persistent order-level constraints across turns (C3)
    if guard.exclude_allergens or intent.exclude_allergens:
        merged_excl = sorted((set(order_excl_list) | set(guard.exclude_allergens) | set(intent.exclude_allergens)) - set(profile.allergens))
        if merged_excl != sorted(order_excl_list):
            order_excl_list = merged_excl
            constraints["order_exclude_allergens"] = order_excl_list
            conv.pending_confirmation_id = None
            await _sync_cart_constraints(db, user.id, order_excl_list, order_diet)
            await revoke_active_confirmations(db, user.id, reason="order_constraints_updated")
    if guard.diet:
        order_diet = guard.diet
        constraints["order_diet"] = order_diet
        await _sync_cart_constraints(db, user.id, order_excl_list, order_diet)
    conv.active_constraints_json = constraints

    eff: EffectiveConstraints = merge_context(
        profile_diet=profile.diet,
        profile_allergens=profile.allergens,
        order_allergens=order_excl_list,
        order_diet=order_diet,
        guard=guard,
        intent=intent,
    )
    if eff.warnings:
        reply_parts.extend(eff.warnings)

    # 7. Execute actions safely (supports multi-action turns e.g. C4: "add 1 idli sambar and cancel last order")
    last_shown = list(conv.last_shown_dish_ids or [])
    cart_changed = False

    for act in intent.actions:
        if act == "usual":
            yield _rec_trace("tool_start", {"tool": "check_usual_memory", "args": {}})
            mem_list = await list_memories(db, user, profile, settings)
            if not mem_list.memories:
                yield _rec_trace(
                    "tool_result",
                    {
                        "tool": "check_usual_memory",
                        "ok": True,
                        "summary": f"0 usual memories ({mem_list.total_completed_orders}/{mem_list.min_orders_required} similar orders)",
                    },
                )
                reply_parts.append(
                    f"Abhi koi 'usual' pattern save nahi hua hai — aapne abhi tak {mem_list.total_completed_orders} completed order kiye hain "
                    f"(kam se kam {mem_list.min_orders_required} similar orders chahiye)."
                    if hinglish_mode
                    else f"Nothing learned yet — you have {mem_list.total_completed_orders} completed order(s), and at least "
                    f"{mem_list.min_orders_required} similar orders are needed to learn a usual recommendation."
                )
                continue

            usual = mem_list.memories[0]
            yield _rec_trace(
                "tool_result",
                {"tool": "check_usual_memory", "ok": True, "summary": f"Found usual from {usual.sample_count} orders"},
            )
            wants_load = bool(
                re.search(r"\b(order|add|mangwao|bhejo|repeat|load)\b", payload.text, re.IGNORECASE)
            )
            if not usual.eligible_all or not usual.restaurant_is_open:
                reply_parts.append(
                    f"Found your usual at {usual.restaurant_name} (from {usual.sample_count} orders), "
                    f"but it cannot be added right now: {usual.blocked_summary}"
                )
                continue

            if wants_load:
                yield _rec_trace("tool_start", {"tool": "load_usual_to_cart", "args": {"memory_id": str(usual.id)}})
                try:
                    loaded = await load_memory_into_cart(db, user, profile, settings, usual.id, replace=False)
                    cart_changed = True
                    yield _rec_trace(
                        "tool_result",
                        {"tool": "load_usual_to_cart", "ok": True, "summary": f"Cart ₹{loaded.cart.total}"},
                    )
                    cards_out.append({"type": "cart", "cart": loaded.cart.model_dump(mode="json")})
                    warn_txt = (" " + " ".join(loaded.warnings)) if loaded.warnings else ""
                    reply_parts.append(
                        f"Aapka usual ({usual.summary}) cart mein add kar diya hai — total ₹{loaded.cart.total}.{warn_txt}"
                        if hinglish_mode
                        else f"Loaded your usual ({usual.summary}) into cart — total ₹{loaded.cart.total}.{warn_txt}"
                    )
                except AppError as exc:
                    yield _rec_trace("tool_result", {"tool": "load_usual_to_cart", "ok": False, "summary": exc.code})
                    reply_parts.append(exc.message)
            else:
                reply_parts.append(
                    f"Your usual is from {usual.restaurant_name}: {', '.join(f'{it.quantity}× {it.dish_name}' for it in usual.items)} "
                    f"(₹{usual.total_current_price}, based on {usual.sample_count} orders). Say 'order my usual' to add it to cart."
                )

        elif act == "track":
            yield _rec_trace("tool_start", {"tool": "track_order", "args": {}})
            orders = await list_orders(db, user)
            if not orders:
                yield _rec_trace("tool_result", {"tool": "track_order", "ok": True, "summary": "0 orders"})
                reply_parts.append(
                    "Abhi aapka koi order place nahi hua hai."
                    if hinglish_mode
                    else "You don't have any placed orders yet."
                )
            else:
                latest = orders[0]
                yield _rec_trace(
                    "tool_result",
                    {"tool": "track_order", "ok": True, "summary": f"{latest.order_number}: {latest.status}"},
                )
                cards_out.append({"type": "order", "order": latest.model_dump(mode="json")})
                reply_parts.append(
                    f"Order {latest.order_number} ({latest.restaurant_name}) abhi {latest.status} stage par hai "
                    f"(₹{latest.total}, ETA {latest.eta_minutes} min, simulated)."
                    if hinglish_mode
                    else f"Order {latest.order_number} from {latest.restaurant_name} is {latest.status} "
                    f"(₹{latest.total}, ETA {latest.eta_minutes} min, simulated)."
                )

        elif act == "cancel":
            yield _rec_trace("tool_start", {"tool": "cancel_order", "args": {}})
            orders = await list_orders(db, user)
            active = next((o for o in orders if o.status not in ("DELIVERED", "CANCELLED")), None)
            if active is None:
                yield _rec_trace("tool_result", {"tool": "cancel_order", "ok": False, "summary": "NO_ACTIVE_ORDER"})
                reply_parts.append("You have no active order eligible for cancellation.")
            else:
                try:
                    cancelled = await cancel_order(db, user, active.order_id, reason="Cancelled via Genie")
                    yield _rec_trace(
                        "tool_result",
                        {"tool": "cancel_order", "ok": True, "summary": f"Cancelled {cancelled.order_number}"},
                    )
                    cards_out.append({"type": "order", "order": cancelled.model_dump(mode="json")})
                    reply_parts.append(f"Cancelled order {cancelled.order_number}.")
                except AppError as exc:
                    yield _rec_trace("tool_result", {"tool": "cancel_order", "ok": False, "summary": exc.code})
                    reply_parts.append(f"Could not cancel {active.order_number}: {exc.message}")

        elif act == "view_cart":
            yield _rec_trace("tool_start", {"tool": "view_cart", "args": {}})
            c = await view_cart(db, user, profile, settings)
            yield _rec_trace(
                "tool_result",
                {"tool": "view_cart", "ok": True, "summary": f"{c.item_count} items, ₹{c.total}"},
            )
            cards_out.append({"type": "cart", "cart": c.model_dump(mode="json")})
            reply_parts.append(
                "Your cart is empty." if not c.items else f"Your cart at {c.restaurant.name} has {c.item_count} item(s) totaling ₹{c.total}."
            )

        elif act in ("set_quantity", "remove"):
            target_qty = 0 if act == "remove" else (intent.quantity or 2)
            target_dish = _resolve_ordinal_dish(intent.refers_to, last_shown)
            cur_cart = await view_cart(db, user, profile, settings)
            dish_id_to_edit: str | None = target_dish["dish_id"] if target_dish else None

            if dish_id_to_edit is None and cur_cart.items:
                if intent.concept_ids:
                    matched_line = next((it for it in cur_cart.items if it.concept_id in intent.concept_ids), None)
                    dish_id_to_edit = matched_line.dish_id if matched_line else None
                elif len(cur_cart.items) == 1:
                    dish_id_to_edit = cur_cart.items[0].dish_id

            if dish_id_to_edit is None and intent.refers_to is None and last_shown:
                # e.g. user said "make it two" right after viewing search results
                dish_id_to_edit = last_shown[0]["dish_id"]

            if dish_id_to_edit is None:
                q_txt = "Which dish would you like me to update? Please mention the dish name or select from search results."
                async for frame in _finalize(q_txt, extra_event=("clarify", {"question": q_txt})):
                    yield frame
                return

            yield _rec_trace(
                "tool_start",
                {"tool": "add_to_cart", "args": {"dish_id": dish_id_to_edit, "quantity": target_qty, "mode": "set"}},
            )
            try:
                updated_cart = await update_cart_item(
                    db,
                    user,
                    profile,
                    settings,
                    CartItemRequest(
                        dish_id=dish_id_to_edit,
                        quantity=target_qty,
                        mode="set",
                        order_exclude_allergens=order_excl_list or None,  # type: ignore[arg-type]
                    ),
                )
                cart_changed = True
                conv.pending_confirmation_id = None
                state.pop("ack_prompted_for", None)
                yield _rec_trace(
                    "tool_result",
                    {"tool": "add_to_cart", "ok": True, "summary": f"Cart total ₹{updated_cart.total}"},
                )
                cards_out.append({"type": "cart", "cart": updated_cart.model_dump(mode="json")})
                reply_parts.append(
                    "Removed item; your cart is now empty."
                    if not updated_cart.items
                    else f"Updated your cart ({updated_cart.item_count} item(s), total ₹{updated_cart.total}). Previous preview was cleared."
                )
            except AppError as exc:
                yield _rec_trace("tool_result", {"tool": "add_to_cart", "ok": False, "summary": exc.code})
                reply_parts.append(exc.message)

        elif act == "swap":
            cur_cart = await view_cart(db, user, profile, settings)
            if not cur_cart.items or cur_cart.restaurant is None:
                reply_parts.append("Your cart is currently empty — tell me which dish you would like to add.")
                continue

            from_q = (intent.swap_from or "").lower()
            target_item = None
            if from_q:
                from_tokens = [tok for tok in re.findall(r"[a-z0-9]+", from_q) if len(tok) >= 3]
                for it in cur_cart.items:
                    hay = f"{it.name} {it.concept_id.replace('-', ' ')}".lower()
                    if from_q in hay or any(tok in hay for tok in from_tokens):
                        target_item = it
                        break
            if target_item is None and len(cur_cart.items) == 1 and from_q in ("", "it", "this", "that"):
                target_item = cur_cart.items[0]

            if target_item is None:
                q_txt = "Which item in your cart would you like to swap?"
                async for frame in _finalize(q_txt, extra_event=("clarify", {"question": q_txt})):
                    yield frame
                return

            yield _rec_trace("tool_start", {"tool": "get_menu", "args": {"restaurant_id": cur_cart.restaurant.id}})
            menu = await get_restaurant_menu(db, cur_cart.restaurant.id, profile, settings)
            yield _rec_trace("tool_result", {"tool": "get_menu", "ok": True, "summary": f"{len(menu.dishes)} dishes"})

            old_menu_dish = next((d for d in menu.dishes if d.id == target_item.dish_id), None)
            old_spice = old_menu_dish.spice_level if old_menu_dish is not None else 5

            candidates = [d for d in menu.dishes if d.allowed and d.is_available and d.id != target_item.dish_id]
            if eff.concept_ids:
                concept_hits = [d for d in candidates if d.concept_id in eff.concept_ids]
                if concept_hits:
                    candidates = concept_hits
            if eff.max_spice is not None:
                stricter_milder = [d for d in candidates if d.spice_level < old_spice and d.spice_level <= eff.max_spice]
                candidates = stricter_milder or [d for d in candidates if d.spice_level <= eff.max_spice]
            elif eff.min_spice is not None:
                candidates = [d for d in candidates if d.spice_level >= eff.min_spice]
            if eff.max_price is not None:
                candidates = [d for d in candidates if d.price <= eff.max_price]

            if not candidates:
                sr = await search_dishes(
                    db,
                    profile,
                    settings,
                    q=intent.swap_to or food_phrase or payload.text,
                    cuisine=eff.cuisine,
                    diet=eff.diet,
                    exclude_allergens=list(eff.all_excluded_allergens),
                    max_price=eff.max_price,
                    max_spice=eff.max_spice,
                    llm_concept_ids=eff.concept_ids,
                    limit=6,
                )
                reply_parts.append(
                    f"No matching replacement for {target_item.name} is currently eligible at {cur_cart.restaurant.name}."
                )
                if sr.results:
                    last_shown = [
                        {
                            "dish_id": d.id,
                            "restaurant_id": d.restaurant_id,
                            "restaurant_name": d.restaurant_name,
                            "name": d.name,
                            "price": d.price,
                            "concept_id": d.concept_id,
                        }
                        for d in sr.results
                    ]
                    cards_out.append({"type": "dishes", "dishes": [d.model_dump(mode="json") for d in sr.results[:4]]})
                    reply_parts.append("Here are eligible options from other restaurants if you'd like to switch.")
                continue

            if eff.max_spice is not None:
                candidates.sort(key=lambda d: (d.spice_level, -d.rating, d.price))
            else:
                candidates.sort(key=lambda d: (-d.rating, d.price))
            replacement = candidates[0]

            yield _rec_trace(
                "tool_start",
                {"tool": "add_to_cart", "args": {"dish_id": target_item.dish_id, "quantity": 0, "mode": "set"}},
            )
            await update_cart_item(
                db,
                user,
                profile,
                settings,
                CartItemRequest(
                    dish_id=target_item.dish_id,
                    quantity=0,
                    mode="set",
                    order_exclude_allergens=order_excl_list or None,  # type: ignore[arg-type]
                ),
            )
            yield _rec_trace("tool_result", {"tool": "add_to_cart", "ok": True, "summary": f"Removed {target_item.name}"})

            yield _rec_trace(
                "tool_start",
                {"tool": "add_to_cart", "args": {"dish_id": replacement.id, "quantity": target_item.quantity, "mode": "add"}},
            )
            updated_cart = await update_cart_item(
                db,
                user,
                profile,
                settings,
                CartItemRequest(
                    dish_id=replacement.id,
                    quantity=target_item.quantity,
                    mode="add",
                    order_exclude_allergens=order_excl_list or None,  # type: ignore[arg-type]
                ),
            )
            cart_changed = True
            conv.pending_confirmation_id = None
            state.pop("ack_prompted_for", None)
            yield _rec_trace("tool_result", {"tool": "add_to_cart", "ok": True, "summary": f"Added {replacement.name}"})
            cards_out.append({"type": "cart", "cart": updated_cart.model_dump(mode="json")})
            reply_parts.append(
                f"Swapped {target_item.name} for {replacement.name} "
                f"(spice {replacement.spice_level}/5, ₹{replacement.price}) at {cur_cart.restaurant.name}. "
                f"Cart total is ₹{updated_cart.total}."
            )

        elif act == "add":
            qty = intent.quantity or 1
            chosen_dish_id: str | None = None
            ord_hit = _resolve_ordinal_dish(intent.refers_to, last_shown)
            if intent.refers_to and ord_hit is None:
                q_txt = "I couldn't find that item in our recent options. Which dish number or name would you like to add?"
                async for frame in _finalize(q_txt, extra_event=("clarify", {"question": q_txt})):
                    yield frame
                return
            if ord_hit:
                chosen_dish_id = ord_hit["dish_id"]
            else:
                # Search eligible dishes matching request before adding
                yield _rec_trace("tool_start", {"tool": "search_dishes", "args": {"q": food_phrase or payload.text}})
                sr = await search_dishes(
                    db,
                    profile,
                    settings,
                    q=food_phrase or payload.text,
                    cuisine=eff.cuisine,
                    diet=eff.diet,
                    exclude_allergens=list(eff.all_excluded_allergens),
                    max_price=eff.max_price,
                    max_eta=eff.max_eta,
                    min_spice=eff.min_spice,
                    max_spice=eff.max_spice,
                    llm_concept_ids=eff.concept_ids,
                    soft_preferences=eff.soft_preferences,
                    meal_period=eff.meal_period,
                    limit=6,
                )
                yield _rec_trace("tool_result", {"tool": "search_dishes", "ok": True, "summary": f"{sr.total} matches"})
                if not sr.results:
                    reply_parts.append(sr.empty_reason or "No eligible dishes matched your constraints.")
                    if sr.alternatives:
                        cards_out.append(
                            {"type": "dishes", "dishes": [d.model_dump(mode="json") for d in sr.alternatives[:3]]}
                        )
                        reply_parts.append("Here are safe alternatives within your restrictions.")
                    continue
                chosen_dish_id = sr.results[0].id
                last_shown = [
                    {
                        "dish_id": d.id,
                        "restaurant_id": d.restaurant_id,
                        "restaurant_name": d.restaurant_name,
                        "name": d.name,
                        "price": d.price,
                        "concept_id": d.concept_id,
                    }
                    for d in sr.results
                ]

            yield _rec_trace(
                "tool_start",
                {"tool": "add_to_cart", "args": {"dish_id": chosen_dish_id, "quantity": qty, "mode": "add"}},
            )
            try:
                updated_cart = await update_cart_item(
                    db,
                    user,
                    profile,
                    settings,
                    CartItemRequest(
                        dish_id=chosen_dish_id,
                        quantity=qty,
                        mode="add",
                        order_exclude_allergens=order_excl_list or None,  # type: ignore[arg-type]
                    ),
                )
                cart_changed = True
                conv.pending_confirmation_id = None
                state.pop("ack_prompted_for", None)
                yield _rec_trace(
                    "tool_result",
                    {"tool": "add_to_cart", "ok": True, "summary": f"Cart total ₹{updated_cart.total}"},
                )
                cards_out.append({"type": "cart", "cart": updated_cart.model_dump(mode="json")})
                hv_note = (
                    f" High-value order (₹{updated_cart.total} > ₹2,000) will require an extra confirmation step."
                    if updated_cart.total > 2000
                    else ""
                )
                reply_parts.append(
                    (
                        f"{updated_cart.restaurant.name} se item cart mein add ho gaya hai. Total ₹{updated_cart.total} ({updated_cart.item_count} item)."
                        if hinglish_mode
                        else f"Added to your cart at {updated_cart.restaurant.name}. Total is ₹{updated_cart.total} ({updated_cart.item_count} item(s))."
                    )
                    + hv_note
                )
            except AppError as exc:
                yield _rec_trace("tool_result", {"tool": "add_to_cart", "ok": False, "summary": exc.code})
                if exc.code == "CART_CONFLICT":
                    cur = exc.details.get("current_restaurant", {}).get("name", "your current restaurant")
                    inc = exc.details.get("incoming_restaurant", {}).get("name", "this restaurant")
                    reply_parts.append(
                        f"Your cart already has items from {cur}, and you can only order from one restaurant at a time. "
                        f"Would you like to replace your cart with {inc}?"
                    )
                else:
                    reply_parts.append(exc.message)

        elif act == "preview":
            yield _rec_trace("tool_start", {"tool": "preview_order", "args": {}})
            try:
                prev = await preview_order(
                    db,
                    user,
                    profile,
                    settings,
                    OrderPreviewRequest(
                        max_total=eff.max_price,
                        order_exclude_allergens=order_excl_list or None,  # type: ignore[arg-type]
                    ),
                )
                conv.pending_confirmation_id = prev.confirmation_id
                state.pop("ack_prompted_for", None)
                yield _rec_trace(
                    "tool_result",
                    {"tool": "preview_order", "ok": True, "summary": f"Preview ₹{prev.total} ({prev.confirmation_id[:12]})"},
                )
                prev_dict = prev.model_dump(mode="json")
                cards_out.append({"type": "preview", "preview": prev_dict})
                yield sse_line("preview", prev_dict)
                ack_txt = (
                    f" Note: requires explicit acknowledgement for {', '.join(prev.requires_ack)}."
                    if prev.requires_ack
                    else ""
                )
                reply_parts.append(
                    f"{prev.restaurant.name} ke liye order preview ready hai: total ₹{prev.total} "
                    f"(ETA {prev.eta_minutes} min, {prev.eta_basis}). Order place karne ke liye 'haan' ya 'yes' likhein.{ack_txt}"
                    if hinglish_mode
                    else f"Order preview ready for {prev.restaurant.name}: ₹{prev.total} total "
                    f"(ETA {prev.eta_minutes} min, {prev.eta_basis}). Reply 'yes' to place the order.{ack_txt}"
                )
            except AppError as exc:
                yield _rec_trace("tool_result", {"tool": "preview_order", "ok": False, "summary": exc.code})
                reply_parts.append(f"Cannot preview order: {exc.message}")

        elif act == "search":
            yield _rec_trace("tool_start", {"tool": "search_dishes", "args": {"q": food_phrase or payload.text}})
            sr = await search_dishes(
                db,
                profile,
                settings,
                q=food_phrase or payload.text,
                cuisine=eff.cuisine,
                diet=eff.diet,
                exclude_allergens=list(eff.all_excluded_allergens),
                max_price=eff.max_price,
                max_eta=eff.max_eta,
                min_spice=eff.min_spice,
                max_spice=eff.max_spice,
                llm_concept_ids=eff.concept_ids,
                soft_preferences=eff.soft_preferences,
                meal_period=eff.meal_period,
                limit=8,
            )
            yield _rec_trace("tool_result", {"tool": "search_dishes", "ok": True, "summary": f"{sr.total} dishes"})
            if sr.results:
                last_shown = [
                    {
                        "dish_id": d.id,
                        "restaurant_id": d.restaurant_id,
                        "restaurant_name": d.restaurant_name,
                        "name": d.name,
                        "price": d.price,
                        "concept_id": d.concept_id,
                    }
                    for d in sr.results
                ]
                cards_out.append(
                    {"type": "dishes", "dishes": [d.model_dump(mode="json") for d in sr.results]}
                )
                top = sr.results[0]
                if hinglish_mode:
                    reply_parts.append(
                        f"{sr.total} safe options mile hain, jaise {top.name} ({top.restaurant_name}) "
                        f"₹{top.price} mein (ETA {top.eta_minutes} min, {sr.eta_basis}). 'Pehla wala add karo' bolein ya card se Add karein."
                    )
                elif tamil_mode:
                    reply_parts.append(
                        f"{sr.total} safe options irukku, e.g. {top.name} ({top.restaurant_name}) "
                        f"₹{top.price} (ETA {top.eta_minutes} min, {sr.eta_basis}). Card-la irundhu add pannunga alladhu 'add the first one' sollunga."
                    )
                else:
                    reply_parts.append(
                        f"Found {sr.total} matching option(s), starting with {top.name} at {top.restaurant_name} "
                        f"for ₹{top.price} ({top.eta_minutes} min, {sr.eta_basis}). Say 'add the first one' or pick from the cards."
                    )
            else:
                reply_parts.append(sr.empty_reason or "No eligible dishes matched your request.")
                if sr.alternatives:
                    last_shown = [
                        {
                            "dish_id": d.id,
                            "restaurant_id": d.restaurant_id,
                            "restaurant_name": d.restaurant_name,
                            "name": d.name,
                            "price": d.price,
                            "concept_id": d.concept_id,
                        }
                        for d in sr.alternatives
                    ]
                    cards_out.append(
                        {"type": "dishes", "dishes": [d.model_dump(mode="json") for d in sr.alternatives[:4]]}
                    )
                    reply_parts.append("Here are safe alternatives within your restrictions.")

    if cart_changed and conv.pending_confirmation_id:
        conv.pending_confirmation_id = None
    conv.last_shown_dish_ids = last_shown
    conv.state_json = state
    final_text = " ".join(p.strip() for p in reply_parts if p and p.strip()) or "How can I help with your order?"
    async for frame in _finalize(final_text):
        yield frame
