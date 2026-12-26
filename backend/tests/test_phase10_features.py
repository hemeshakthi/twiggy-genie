"""Phase 10 tests: G1 streaming/traces, G2 preference memory, G3 order SSE, Hinglish, and Voice V3 hesitation."""

from __future__ import annotations

import asyncio
import json
import sys
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

import httpx
import pytest
from sqlalchemy import select, text

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.core.config import get_settings
from app.db.session import get_async_engine, get_sync_engine
from app.intelligence.intent_parser import extract_food_phrase, parse_intent_deterministic
from app.intelligence.restriction_guard import detect_hinglish, run_restriction_guard
from app.main import create_app
from app.models.catalogue import Dish


def _run_async(coro):
    if sys.platform == "win32":
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
    return asyncio.run(coro)


def _parse_sse(raw: str) -> list[tuple[str, dict]]:
    events: list[tuple[str, dict]] = []
    for block in raw.strip().split("\n\n"):
        if not block.strip():
            continue
        ev_name = "message"
        data_parts: list[str] = []
        for line in block.splitlines():
            if line.startswith("event:"):
                ev_name = line.split(":", 1)[1].strip()
            elif line.startswith("data:"):
                data_parts.append(line.split(":", 1)[1].strip())
        if data_parts:
            events.append((ev_name, json.loads("".join(data_parts))))
    return events


@pytest.fixture(autouse=True)
def _clean_phase10(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("DB_USE_NULL_POOL", "true")
    get_settings.cache_clear()
    get_async_engine.cache_clear()
    created_emails: list[str] = []
    yield created_emails
    with get_sync_engine().begin() as conn:
        for email in created_emails:
            conn.execute(text("DELETE FROM users WHERE lower(email) = lower(:e)"), {"e": email})
        conn.execute(text("DELETE FROM rate_limit_buckets WHERE subject LIKE 'testclient%' OR subject LIKE '127.%'"))


def test_hinglish_and_voice_hesitation_unit_extraction() -> None:
    """Q2-Q4 & V3: verify Hinglish qty/negation/budget/spice/concept extraction & hesitation clarify."""
    g1 = run_restriction_guard("do masala dosa bina moongfali 300 ke andar kam mirchi", profile_allergens=())
    assert g1.quantity == 2
    assert g1.exclude_allergens == {"peanut"}
    assert g1.max_price == 300
    assert g1.max_spice == 2
    assert detect_hinglish("do masala dosa bina moongfali 300 ke andar") is True

    intent1 = parse_intent_deterministic("do masala dosa bina moongfali 300 ke andar", g1)
    assert "masala-dosa" in intent1.concept_ids
    assert intent1.quantity == 2

    g2 = run_restriction_guard("ek pao bhaji aur dahi mat dalna 250 se kam", profile_allergens=())
    assert g2.quantity == 1
    assert "dairy" in g2.exclude_allergens
    assert g2.max_price == 250
    intent2 = parse_intent_deterministic("ek pao bhaji aur dahi mat dalna", g2)
    assert "pav-bhaji" in intent2.concept_ids

    g_ambig = run_restriction_guard("yeah... no masala dosa", profile_allergens=())
    assert "ambiguous_voice_hesitation" in g_ambig.ambiguities
    assert g_ambig.clarifying_questions

    g_ambig_hi = run_restriction_guard("haan... nahi chahiye", profile_allergens=())
    assert "ambiguous_voice_hesitation" in g_ambig_hi.ambiguities

    # Ensure time numbers never leak into quantity
    g_time = run_restriction_guard("show masala dosa within 30 minutes", profile_allergens=())
    assert g_time.quantity is None
    assert g_time.max_eta == 30

    assert "masala dosa" in extract_food_phrase("do masala dosa 300 ke andar mangwao").lower()


def test_g2_memory_derivation_revalidation_delete_and_genie_hinglish(
    _clean_phase10: list[str],
) -> None:
    """G1, G2 (P5, E6-E9, EV4), Hinglish & V3 inside live FastAPI + Neon PostgreSQL."""
    email_a = f"p10a-{uuid.uuid4().hex[:8]}@twiggy.test"
    email_b = f"p10b-{uuid.uuid4().hex[:8]}@twiggy.test"
    _clean_phase10.extend([email_a, email_b])

    async def scenario():
        app = create_app()
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://localhost:8000") as client:
            # Find a guaranteed open pure-veg masala-dosa with known allergen (or dairy-free veg dish)
            async with httpx.AsyncClient(transport=transport, base_url="http://localhost:8000") as helper:
                r_su = await helper.post(
                    "/api/signup",
                    json={
                        "email": email_a,
                        "password": "StrongPass!2026",
                        "diet": "veg",
                        "allergens": ["peanut"],
                        "city": "Bengaluru",
                        "budget": 900,
                    },
                )
                assert r_su.status_code == 201
                csrf_a = r_su.json()["csrf_token"]
                hdr_a = {"Origin": "http://localhost:8000", "X-CSRF-Token": csrf_a}

                # Pick a dish with dairy allergen (e.g. paneer-butter-masala) so we can test E7 profile tightening
                r_sr = await helper.get("/api/search?q=Paneer+Butter+Masala&open_only=true&limit=1")
                assert r_sr.status_code == 200
                dish = r_sr.json()["results"][0]
                assert "dairy" in dish["allergens"]
                dish_id = dish["id"]

                # E9 Cold start (<3 orders -> 0 memories)
                r_mem0 = await helper.get("/api/memory")
                assert r_mem0.status_code == 200
                assert r_mem0.json()["memories"] == []
                assert r_mem0.json()["total_completed_orders"] == 0

                # Place 2 identical orders (<3 threshold still yields 0 memories)
                for i in range(2):
                    assert (await helper.post("/api/cart/items", json={"dish_id": dish_id, "quantity": 1, "mode": "set"}, headers=hdr_a)).status_code == 200
                    prev = (await helper.post("/api/cart/preview", json={}, headers=hdr_a)).json()
                    ord_res = await helper.post("/api/orders", json={"confirmation_id": prev["confirmation_id"], "acknowledge": prev["requires_ack"], "idempotency_key": f"p10-ord-{i}-{uuid.uuid4().hex[:6]}"}, headers=hdr_a)
                    assert ord_res.status_code == 201

                r_mem2 = await helper.get("/api/memory")
                assert r_mem2.json()["total_completed_orders"] == 2
                assert r_mem2.json()["memories"] == []

                # Genie reports honest <3 threshold when asked for usual
                r_chat_cold = await helper.post(
                    "/api/chat",
                    json={"message_id": f"u-{uuid.uuid4().hex[:8]}", "text": "order my usual", "input_mode": "text"},
                    headers=hdr_a,
                )
                evs_cold = _parse_sse(r_chat_cold.text)
                assert any("at least 3 similar orders" in d.get("delta", "") for e, d in evs_cold if e == "text_delta")

                # Place 3rd identical order -> derives Usual memory
                assert (await helper.post("/api/cart/items", json={"dish_id": dish_id, "quantity": 1, "mode": "set"}, headers=hdr_a)).status_code == 200
                prev3 = (await helper.post("/api/cart/preview", json={}, headers=hdr_a)).json()
                ord3 = await helper.post("/api/orders", json={"confirmation_id": prev3["confirmation_id"], "acknowledge": prev3["requires_ack"], "idempotency_key": f"p10-ord-3-{uuid.uuid4().hex[:6]}"}, headers=hdr_a)
                assert ord3.status_code == 201

                r_mem3 = await helper.get("/api/memory")
                assert r_mem3.status_code == 200
                mems = r_mem3.json()["memories"]
                assert len(mems) == 1
                mem = mems[0]
                assert mem["sample_count"] == 3
                assert len(mem["source_order_ids"]) == 3
                assert mem["eligible_all"] is True

                # E7 Conflict: tighten profile with dairy allergen -> usual must NOT bypass or load
                assert (await helper.patch("/api/me", json={"allergens": ["peanut", "dairy"]}, headers=hdr_a)).status_code == 200
                r_mem_blocked = await helper.get("/api/memory")
                assert r_mem_blocked.json()["memories"][0]["eligible_all"] is False
                r_load_blocked = await helper.post(f"/api/memory/{mem['id']}/load", json={"replace": False}, headers=hdr_a)
                assert r_load_blocked.status_code == 422
                assert r_load_blocked.json()["error"]["code"] == "POLICY_BLOCKED"

                # Restore profile allergens and verify Genie Hinglish + G1 trace correlation
                assert (await helper.patch("/api/me", json={"allergens": ["peanut"]}, headers=hdr_a)).status_code == 200
                r_hi = await helper.post(
                    "/api/chat",
                    json={"message_id": f"hi-{uuid.uuid4().hex[:8]}", "text": "masala dosa bina moongfali 300 ke andar dikhao", "input_mode": "text"},
                    headers=hdr_a,
                )
                evs_hi = _parse_sse(r_hi.text)
                starts = [d for e, d in evs_hi if e == "tool_start"]
                results = [d for e, d in evs_hi if e == "tool_result"]
                assert starts and results
                assert starts[0]["trace_id"] == results[0]["trace_id"]
                assert isinstance(results[0].get("duration_ms"), (int, float))
                deltas = "".join(d.get("delta", "") for e, d in evs_hi if e == "text_delta")
                assert "safe options mile hain" in deltas

                # Voice hesitation V3 triggers clarify cleanly without cart changes
                r_v3 = await helper.post(
                    "/api/chat",
                    json={"message_id": f"v3-{uuid.uuid4().hex[:8]}", "text": "yeah... no masala dosa", "input_mode": "voice"},
                    headers=hdr_a,
                )
                evs_v3 = _parse_sse(r_v3.text)
                assert any(e == "clarify" for e, _ in evs_v3)

                # Cross-user ownership on /api/memory/{id} -> 404
                r_su_b = await client.post(
                    "/api/signup",
                    json={"email": email_b, "password": "StrongPass!2026", "diet": "veg", "allergens": [], "city": "Bengaluru", "budget": 500},
                )
                hdr_b = {"Origin": "http://localhost:8000", "X-CSRF-Token": r_su_b.json()["csrf_token"]}
                r_cross = await client.delete(f"/api/memory/{mem['id']}", headers=hdr_b)
                assert r_cross.status_code == 404

                # E8 Delete single memory -> stays suppressed on subsequent GET /api/memory
                r_del = await helper.delete(f"/api/memory/{mem['id']}", headers=hdr_a)
                assert r_del.status_code == 200
                r_after_del = await helper.get("/api/memory")
                assert r_after_del.json()["memories"] == []

                # Clear all memory resets cleanly
                assert (await helper.delete("/api/memory", headers=hdr_a)).status_code == 200

    _run_async(scenario())


def test_g3_live_order_sse_catchup_and_isolation(_clean_phase10: list[str]) -> None:
    """G3 (R3, R4, SIM1, UE11): SSE order stream emits retry/state, catches up overdue events, isolates users."""
    email_a = f"p10sse-a-{uuid.uuid4().hex[:8]}@twiggy.test"
    email_b = f"p10sse-b-{uuid.uuid4().hex[:8]}@twiggy.test"
    _clean_phase10.extend([email_a, email_b])

    async def scenario():
        app = create_app()
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://localhost:8000") as ca, httpx.AsyncClient(
            transport=transport, base_url="http://localhost:8000"
        ) as cb:
            ra = await ca.post(
                "/api/signup",
                json={"email": email_a, "password": "StrongPass!2026", "diet": "veg", "allergens": [], "city": "Bengaluru", "budget": 500},
            )
            ha = {"Origin": "http://localhost:8000", "X-CSRF-Token": ra.json()["csrf_token"]}
            sr = await ca.get("/api/search?q=Masala+Dosa&open_only=true&limit=1")
            dish_id = sr.json()["results"][0]["id"]

            await ca.post("/api/cart/items", json={"dish_id": dish_id, "quantity": 1, "mode": "set"}, headers=ha)
            prev = (await ca.post("/api/cart/preview", json={}, headers=ha)).json()
            ord_res = await ca.post(
                "/api/orders",
                json={"confirmation_id": prev["confirmation_id"], "acknowledge": prev["requires_ack"], "idempotency_key": f"sse-{uuid.uuid4().hex[:6]}"},
                headers=ha,
            )
            assert ord_res.status_code == 201
            order_id = ord_res.json()["order_id"]

            # Fast-forward due_accepted_at & due_preparing_at in DB to verify catch-up over SSE
            past = datetime.now(timezone.utc) - timedelta(seconds=30)
            with get_sync_engine().begin() as conn:
                conn.execute(
                    text("UPDATE orders SET due_accepted_at = :p, due_preparing_at = :p WHERE id = :oid"),
                    {"p": past, "oid": uuid.UUID(order_id)},
                )

            r_sse = await ca.get(f"/api/orders/{order_id}/events?once=true")
            assert r_sse.status_code == 200
            assert "retry: 2000" in r_sse.text
            events = _parse_sse(r_sse.text)
            state_ev = next(d for e, d in events if e == "state")
            assert state_ev["order"]["status"] == "PREPARING"
            assert state_ev["order"]["simulated"] is True

            # Cross-user SSE access is blocked with 404
            rb = await cb.post(
                "/api/signup",
                json={"email": email_b, "password": "StrongPass!2026", "diet": "veg", "allergens": [], "city": "Bengaluru", "budget": 500},
            )
            assert rb.status_code == 201
            r_other = await cb.get(f"/api/orders/{order_id}/events?once=true")
            assert r_other.status_code == 404

    _run_async(scenario())
