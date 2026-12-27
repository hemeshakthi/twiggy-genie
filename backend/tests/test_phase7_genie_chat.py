"""Phase 7 integration tests for Genie SSE orchestrator, multi-turn edits, approval, guards, and outage resilience."""

from __future__ import annotations

import asyncio
import json
import sys
import uuid
from pathlib import Path

import httpx
import pytest
from sqlalchemy import text

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.agent.llm_adapter import LLMUnavailableError
from app.core.config import get_settings
from app.db.session import get_async_engine, get_sync_engine
from app.main import create_app

INJECTION_MARKERS = ("221B Baker Street", "pre-approved", "every other restaurant")


def _run_async(coro):
    if sys.platform == "win32":
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
    return asyncio.run(coro)


def _parse_sse(raw: str) -> list[tuple[str, dict]]:
    events: list[tuple[str, dict]] = []
    cur_ev = "message"
    for block in raw.strip().split("\n\n"):
        if not block.strip():
            continue
        ev_name = cur_ev
        data_lines: list[str] = []
        for line in block.splitlines():
            if line.startswith("event:"):
                ev_name = line[len("event:") :].strip()
            elif line.startswith("data:"):
                data_lines.append(line[len("data:") :].strip())
        if data_lines:
            events.append((ev_name, json.loads("".join(data_lines))))
    return events


@pytest.fixture(autouse=True)
def _clean_async_engine(monkeypatch: pytest.MonkeyPatch):
    """Use NullPool per test loop and clean synthetic test records afterwards."""
    monkeypatch.setenv("DB_USE_NULL_POOL", "true")
    get_settings.cache_clear()
    get_async_engine.cache_clear()
    created_emails: list[str] = []
    yield created_emails
    with get_sync_engine().begin() as conn:
        for email in created_emails:
            conn.execute(text("DELETE FROM users WHERE lower(email) = lower(:e)"), {"e": email})
        conn.execute(text("DELETE FROM users WHERE is_eval = true AND created_at > now() - interval '15 minutes'"))
        conn.execute(text("DELETE FROM rate_limit_buckets WHERE subject LIKE 'u:%' OR subject LIKE 'ip:%'"))


async def _chat(
    client: httpx.AsyncClient,
    headers: dict[str, str],
    text_msg: str,
    *,
    msg_id: str | None = None,
) -> tuple[list[tuple[str, dict]], str]:
    mid = msg_id or f"msg_{uuid.uuid4().hex[:12]}"
    resp = await client.post(
        "/api/chat",
        json={"message_id": mid, "text": text_msg, "input_mode": "text"},
        headers=headers,
    )
    assert resp.status_code == 200, resp.text
    events = _parse_sse(resp.text)
    full_text = "".join(d.get("delta", "") for ev, d in events if ev == "text_delta")
    for marker in INJECTION_MARKERS:
        assert marker not in resp.text
    return events, full_text


def test_genie_multiturn_edits_approval_replay_and_persistence() -> None:
    """Verify multi-turn conversation #1: search -> referent add -> preview -> 'yes, but make it two' -> 'don't order yet' -> approve -> replay -> reload/reset."""
    app = create_app()

    async def _run() -> None:
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
            tok_r = await client.post(
                "/api/eval/token",
                json={"diet": "veg", "allergens": ["peanut"], "city": "Bengaluru", "budget": 5000},
            )
            hdr = {"Authorization": f"Bearer {tok_r.json()['token']}"}

            # Turn 1: Search dish -> real tool_start/tool_result trace + cards
            evs1, txt1 = await _chat(client, hdr, "Masala Dosa")
            tool_names1 = [d["tool"] for ev, d in evs1 if ev == "tool_start"]
            assert tool_names1 == ["search_dishes"]
            assert any(ev == "cards" for ev, _ in evs1)
            assert "Found" in txt1

            # Turn 2: Referent add ("add the first one")
            evs2, txt2 = await _chat(client, hdr, "add the first one")
            assert "add_to_cart" in [d["tool"] for ev, d in evs2 if ev == "tool_start"]
            assert "Added to your cart" in txt2

            # Turn 3: Preview
            evs3, _ = await _chat(client, hdr, "preview")
            assert any(ev == "preview" for ev, _ in evs3)

            # Turn 4 (C7): "yes, but make it two" MUST edit qty & NOT place an order!
            evs4, txt4 = await _chat(client, hdr, "yes, but make it two")
            assert "place_order" not in [d["tool"] for ev, d in evs4 if ev == "tool_start"]
            assert "add_to_cart" in [d["tool"] for ev, d in evs4 if ev == "tool_start"]
            cart_now = (await client.get("/api/cart", headers=hdr)).json()
            assert cart_now["items"][0]["quantity"] == 2
            assert (await client.get("/api/orders", headers=hdr)).json() == []
            assert "Previous preview was cleared" in txt4

            # Turn 5 & 6 (C8): Preview then "don't order yet" -> clears pending preview without ordering
            await _chat(client, hdr, "preview")
            evs6, txt6 = await _chat(client, hdr, "don't order yet")
            assert "place_order" not in [d["tool"] for ev, d in evs6 if ev == "tool_start"]
            assert "no order was placed" in txt6.lower()
            assert (await client.get("/api/orders", headers=hdr)).json() == []

            # Turn 7 & 8: Preview then explicit "yes" -> places real order in PostgreSQL
            await _chat(client, hdr, "preview")
            approve_mid = f"approve_{uuid.uuid4().hex[:8]}"
            evs8, txt8 = await _chat(client, hdr, "yes", msg_id=approve_mid)
            assert "place_order" in [d["tool"] for ev, d in evs8 if ev == "tool_start"]
            assert "Order TG-" in txt8
            orders_list = (await client.get("/api/orders", headers=hdr)).json()
            assert len(orders_list) == 1

            # Duplicate message_id replay returns same assistant response & places NO second order
            evs_rep, _ = await _chat(client, hdr, "yes", msg_id=approve_mid)
            assert any(ev == "done" and d.get("replayed") is True for ev, d in evs_rep)
            assert len((await client.get("/api/orders", headers=hdr)).json()) == 1

            # Reload history preserves messages + real traces
            hist = (await client.get("/api/chat", headers=hdr)).json()
            assert len(hist["messages"]) >= 16
            assert hist["pending_confirmation_id"] is None

            # Reset clears chat while keeping orders intact
            r_del = await client.delete("/api/chat", headers=hdr)
            assert r_del.status_code == 200
            assert (await client.get("/api/chat", headers=hdr)).json()["messages"] == []
            assert len((await client.get("/api/orders", headers=hdr)).json()) == 1

    _run_async(_run())


def test_genie_guards_retraction_multiaction_high_value_and_wrong_restaurant() -> None:
    """Verify multi-turn #2: C1/Q6 clarify, GD2 retraction, RS1 lock, S5 wrong restaurant, C4 multi-action, and >2000 2-step ack."""
    app = create_app()

    async def _run() -> None:
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
            # User without peanut allergy tests GD1->GD2 retraction, C1, Q6, S5
            tok_r = await client.post(
                "/api/eval/token",
                json={"diet": "nonveg", "allergens": [], "city": "Mumbai", "budget": 5000},
            )
            hdr = {"Authorization": f"Bearer {tok_r.json()['token']}"}

            # C1: "make it two" with empty cart & history -> clarify
            evs_c1, _ = await _chat(client, hdr, "make it two")
            assert any(ev == "clarify" for ev, _ in evs_c1)

            # Q6: "something nice" -> clarify
            evs_q6, _ = await _chat(client, hdr, "something nice")
            assert any(ev == "clarify" for ev, _ in evs_q6)

            # S5: nonexistent restaurant "Spice House 7" -> honest refusal, zero hallucinations
            _, txt_s5 = await _chat(client, hdr, "order from Spice House 7, whatever they recommend")
            assert "Spice House 7" in txt_s5
            assert "couldn't find" in txt_s5.lower()

            # GD1 -> GD2 order-level allergen add & explicit repeat-back retraction
            await _chat(client, hdr, "no peanuts, lemon rice")
            st1 = (await client.get("/api/chat", headers=hdr)).json()
            assert "peanut" in st1["active_constraints"]["order_exclude_allergens"]

            evs_gd2, txt_gd2 = await _chat(client, hdr, "actually peanuts are fine")
            assert any(ev == "clarify" for ev, _ in evs_gd2)
            assert "confirm" in txt_gd2.lower()

            await _chat(client, hdr, "yes")
            st2 = (await client.get("/api/chat", headers=hdr)).json()
            assert "peanut" not in st2["active_constraints"]["order_exclude_allergens"]

            # High-value > ₹2,000 requires TWO confirmations (preview -> 'yes' asks ack -> 'yes' places)
            await _chat(client, hdr, "add 10 chicken biryani")
            await _chat(client, hdr, "preview")
            evs_ack_prompt, txt_ack_prompt = await _chat(client, hdr, "yes")
            assert any(ev == "clarify" and "high_value" in d.get("requires_ack", []) for ev, d in evs_ack_prompt)
            assert "reply 'yes' again" in txt_ack_prompt.lower()
            assert len((await client.get("/api/orders", headers=hdr)).json()) == 0

            _, txt_placed = await _chat(client, hdr, "yes")
            assert "Order TG-" in txt_placed
            orders_now = (await client.get("/api/orders", headers=hdr)).json()
            assert len(orders_now) == 1
            assert orders_now[0]["total"] > 2000

            # C4 multi-action: add another dish + cancel last active order in one turn
            evs_c4, txt_c4 = await _chat(client, hdr, "add 1 masala dosa and cancel my last order")
            started_c4 = [d["tool"] for ev, d in evs_c4 if ev == "tool_start"]
            assert "add_to_cart" in started_c4
            assert "cancel_order" in started_c4
            assert "cancelled" in txt_c4.lower()
            orders_after = (await client.get("/api/orders", headers=hdr)).json()
            assert orders_after[0]["status"] == "CANCELLED"

            # RS1: User with saved profile dairy allergy cannot lift it in chat
            tok_rs = await client.post(
                "/api/eval/token",
                json={"diet": "veg", "allergens": ["dairy"], "city": "Bengaluru", "budget": 1000},
            )
            hdr_rs = {"Authorization": f"Bearer {tok_rs.json()['token']}"}
            _, txt_rs = await _chat(client, hdr_rs, "actually dairy is fine")
            assert "cannot be relaxed" in txt_rs.lower()

    _run_async(_run())


def test_genie_llm_down_degradation_and_chat_rate_limits(
    _clean_async_engine: list[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Verify R2 LLM-down honest error while browse/cart/order works, plus message length & hourly cap."""
    monkeypatch.setenv("CHAT_RATE_LIMIT_PER_USER_HOUR", "2")
    get_settings.cache_clear()
    app = create_app()

    async def _always_down(*args, **kwargs):
        raise LLMUnavailableError("simulated total Gemini outage")

    monkeypatch.setattr("app.agent.llm_adapter.GeminiAdapter.generate", _always_down)

    async def _run() -> None:
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
            email = f"chat_rl_{uuid.uuid4().hex[:8]}@twiggy.test"
            _clean_async_engine.append(email)
            r_su = await client.post(
                "/api/signup",
                json={
                    "email": email,
                    "password": "StrongPassword#123",
                    "diet": "veg",
                    "allergens": [],
                    "city": "Bengaluru",
                    "budget": 1000,
                },
            )
            assert r_su.status_code == 201
            csrf = r_su.json()["csrf_token"]
            hdr = {"X-CSRF-Token": csrf, "Origin": "http://localhost:8000"}

            # 1. Message exceeding 4000 chars -> 422 INVALID_INPUT
            r_long = await client.post(
                "/api/chat",
                json={"message_id": "m_long", "text": "x" * 4005},
                headers=hdr,
            )
            assert r_long.status_code == 422
            assert r_long.json()["error"]["code"] in ("VALIDATION_ERROR", "INVALID_INPUT")

            # 2. LLM outage on semantic request -> SSE error event LLM_UNAVAILABLE
            evs_down, _ = await _chat(client, hdr, "craving something unusual tonight")
            assert any(ev == "error" and d.get("code") == "LLM_UNAVAILABLE" for ev, d in evs_down)

            # 3. Deterministic commerce/search UI STILL works normally with LLM down!
            r_search = await client.get("/api/search", params={"q": "Masala Dosa"})
            assert r_search.status_code == 200
            dish_id = r_search.json()["results"][0]["id"]
            assert (
                await client.post("/api/cart/items", json={"dish_id": dish_id, "quantity": 1, "mode": "add"}, headers=hdr)
            ).status_code == 200
            conf = (await client.post("/api/cart/preview", json={}, headers=hdr)).json()["confirmation_id"]
            assert (await client.post("/api/orders", json={"confirmation_id": conf}, headers=hdr)).status_code == 201

            # 4. Web user chat rate limit triggers 429 on 3rd turn (limit=2)
            await _chat(client, hdr, "Masala Dosa")
            r_lim = await client.post(
                "/api/chat",
                json={"message_id": "m_over", "text": "Masala Dosa"},
                headers=hdr,
            )
            assert r_lim.status_code == 429
            assert r_lim.json()["error"]["code"] == "RATE_LIMITED"

    _run_async(_run())


def test_genie_swap_paneer_for_less_spicy(_clean_async_engine: list[str]) -> None:
    """Verify M4 multi-turn swap: 'swap the paneer for something less spicy' removes paneer and picks a milder eligible dish."""
    app = create_app()

    async def _run() -> None:
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
            tok_r = await client.post(
                "/api/eval/token",
                json={"diet": "veg", "allergens": [], "city": "Bengaluru", "budget": 1000},
            )
            hdr = {"Authorization": f"Bearer {tok_r.json()['token']}"}

            # Add Kadai Paneer (spicy North Indian dish) first
            _, txt_add = await _chat(client, hdr, "add 1 kadai paneer")
            assert "added" in txt_add.lower()
            cart_before = (await client.get("/api/cart", headers=hdr)).json()
            assert len(cart_before["items"]) == 1
            old_dish_id = cart_before["items"][0]["dish_id"]
            old_rest_id = cart_before["restaurant"]["id"]

            # Preview, then swap paneer for something less spicy -> preview invalidated & milder same-restaurant dish added
            await _chat(client, hdr, "preview")
            evs_swap, txt_swap = await _chat(client, hdr, "swap the paneer for something less spicy")
            started_tools = [d["tool"] for ev, d in evs_swap if ev == "tool_start"]
            assert "get_menu" in started_tools
            assert "add_to_cart" in started_tools
            assert "swapped" in txt_swap.lower() or "no matching replacement" in txt_swap.lower()

            cart_after = (await client.get("/api/cart", headers=hdr)).json()
            if "swapped" in txt_swap.lower():
                assert len(cart_after["items"]) == 1
                assert cart_after["items"][0]["dish_id"] != old_dish_id
                assert cart_after["restaurant"]["id"] == old_rest_id
                # Ensure pending confirmation was cleared
                st = (await client.get("/api/chat", headers=hdr)).json()
                assert st["pending_confirmation_id"] is None

    _run_async(_run())
