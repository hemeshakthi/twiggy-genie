"""Phase 12 tests: Favourites & recent searches (EX1), Saved meals (EX2), Notices (EX5), and Tamil-English (Q4)."""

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

from app.core.config import get_settings
from app.db.session import get_async_engine, get_sync_engine
from app.intelligence.restriction_guard import detect_tamil_english, run_restriction_guard
from app.main import create_app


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
def _clean_phase12(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("DB_USE_NULL_POOL", "true")
    get_settings.cache_clear()
    get_async_engine.cache_clear()
    created_emails: list[str] = []
    yield created_emails
    with get_sync_engine().begin() as conn:
        for email in created_emails:
            conn.execute(text("DELETE FROM users WHERE lower(email) = lower(:e)"), {"e": email})
        conn.execute(text("DELETE FROM rate_limit_buckets WHERE subject LIKE 'testclient%' OR subject LIKE '127.%'"))


def test_tamil_english_q4_unit_guard() -> None:
    """Q4: verify Tamil-English quantity, allergen negation, budget 'kulla', and spice extraction."""
    q1 = "rendu masala dosa verkadalai vendam 300 kulla kaaram kammi"
    g1 = run_restriction_guard(q1, profile_allergens=())
    assert detect_tamil_english(q1) is True
    assert g1.quantity == 2
    assert g1.exclude_allergens == {"peanut"}
    assert g1.max_price == 300
    assert g1.max_spice == 2

    q2 = "onnu elumichai sadam muttai illama nalla kaaram"
    g2 = run_restriction_guard(q2, profile_allergens=())
    assert detect_tamil_english(q2) is True
    assert g2.quantity == 1
    assert g2.exclude_allergens == {"egg"}
    assert g2.min_spice == 4


def test_extras_favourites_recent_saved_meals_notices_and_tamil_genie(
    _clean_phase12: list[str],
) -> None:
    """Verify EX1, EX2, EX5, cross-user ownership, live revalidation, and Q4 Tamil-English Genie flow."""
    email_a = f"p12a-{uuid.uuid4().hex[:8]}@twiggy.test"
    email_b = f"p12b-{uuid.uuid4().hex[:8]}@twiggy.test"
    _clean_phase12.extend([email_a, email_b])

    async def _scenario() -> None:
        app = create_app()
        transport = httpx.ASGITransport(app=app)
        async with (
            httpx.AsyncClient(transport=transport, base_url="http://localhost:8000") as client_a,
            httpx.AsyncClient(transport=transport, base_url="http://localhost:8000") as client_b,
        ):
            ra = await client_a.post(
                "/api/signup",
                json={
                    "email": email_a,
                    "password": "StrongPass!2026",
                    "diet": "veg",
                    "allergens": ["peanut"],
                    "city": "Bengaluru",
                    "budget": 1000,
                },
            )
            assert ra.status_code == 201
            hdr_a = {"Origin": "http://localhost:8000", "X-CSRF-Token": ra.json()["csrf_token"]}

            rb = await client_b.post(
                "/api/signup",
                json={
                    "email": email_b,
                    "password": "StrongPass!2026",
                    "diet": "veg",
                    "allergens": [],
                    "city": "Bengaluru",
                    "budget": 1000,
                },
            )
            assert rb.status_code == 201
            hdr_b = {"Origin": "http://localhost:8000", "X-CSRF-Token": rb.json()["csrf_token"]}

            # 1. EX1 Recent Searches recorded automatically on /api/search & user-isolated
            rs = await client_a.get("/api/search", params={"q": "Paneer Butter Masala", "open_only": "true"})
            assert rs.status_code == 200
            dairy_dish = rs.json()["results"][0]
            assert "dairy" in dairy_dish["allergens"]

            rec_a = (await client_a.get("/api/recent-searches")).json()
            assert any(r["query_text"] == "Paneer Butter Masala" for r in rec_a)
            assert (await client_b.get("/api/recent-searches")).json() == []
            assert (await client_b.delete(f"/api/recent-searches/{rec_a[0]['id']}", headers=hdr_b)).status_code == 404

            # Find another open restaurant in Bengaluru for cart-conflict testing
            other_sr = await client_a.get("/api/search", params={"q": "Masala Dosa", "open_only": "true"})
            other_dish = next(d for d in other_sr.json()["results"] if d["restaurant_id"] != dairy_dish["restaurant_id"])

            # 2. EX1 Favourites (dish + restaurant + unknown 404)
            assert (
                await client_a.post(
                    "/api/favourites",
                    headers=hdr_a,
                    json={"target_type": "dish", "target_id": "D999999"},
                )
            ).status_code == 404

            rf1 = await client_a.post(
                "/api/favourites",
                headers=hdr_a,
                json={"target_type": "dish", "target_id": dairy_dish["id"]},
            )
            assert rf1.status_code == 201
            rf2 = await client_a.post(
                "/api/favourites",
                headers=hdr_a,
                json={"target_type": "restaurant", "target_id": dairy_dish["restaurant_id"]},
            )
            assert rf2.status_code == 201
            favs = rf2.json()
            assert len(favs["dishes"]) == 1 and favs["dishes"][0]["dish"]["allowed"] is True
            assert len(favs["restaurants"]) == 1

            # 3. EX2 Saved Meal Combo from cart + duplicate 409 + conflict 409 + load
            assert (
                await client_a.post(
                    "/api/cart/items",
                    headers=hdr_a,
                    json={"dish_id": dairy_dish["id"], "quantity": 2, "mode": "set"},
                )
            ).status_code == 200
            rsm = await client_a.post(
                "/api/saved-meals",
                headers=hdr_a,
                json={"name": "Paneer Combo", "from_cart": True},
            )
            assert rsm.status_code == 201, rsm.text
            meal_id = rsm.json()["id"]
            assert rsm.json()["eligible_all"] is True

            # Duplicate name -> 409
            assert (
                await client_a.post(
                    "/api/saved-meals",
                    headers=hdr_a,
                    json={"name": "Paneer Combo", "from_cart": True},
                )
            ).status_code == 409

            # User B cannot load or delete User A's saved meal
            assert (await client_b.delete(f"/api/saved-meals/{meal_id}", headers=hdr_b)).status_code == 404
            assert (await client_b.post(f"/api/saved-meals/{meal_id}/load", headers=hdr_b, json={})).status_code == 404

            # Switch User A cart to another restaurant -> load saved meal raises 409 CART_CONFLICT unless replace=True
            assert (
                await client_a.post(
                    "/api/cart/items",
                    headers=hdr_a,
                    json={"dish_id": other_dish["id"], "quantity": 1, "mode": "set", "replace": True},
                )
            ).status_code == 200
            assert (
                await client_a.post(f"/api/saved-meals/{meal_id}/load", headers=hdr_a, json={"replace": False})
            ).status_code == 409

            r_load = await client_a.post(
                f"/api/saved-meals/{meal_id}/load", headers=hdr_a, json={"replace": True}
            )
            assert r_load.status_code == 200
            assert r_load.json()["cart"]["items"][0]["dish_id"] == dairy_dish["id"]

            # 4. Place real order -> EX5 Activity Notices populated & dismissible
            prev = (await client_a.post("/api/cart/preview", headers=hdr_a, json={})).json()
            r_ord = await client_a.post(
                "/api/orders",
                headers=hdr_a,
                json={
                    "confirmation_id": prev["confirmation_id"],
                    "acknowledge": prev["requires_ack"],
                    "idempotency_key": f"p12-ord-{uuid.uuid4().hex[:8]}",
                },
            )
            assert r_ord.status_code == 201
            ord_num = r_ord.json()["order_number"]

            r_not = await client_a.get("/api/notices")
            assert r_not.status_code == 200
            notices_data = r_not.json()
            assert notices_data["unread_count"] >= 1
            matching_notice = next(n for n in notices_data["notices"] if ord_num in n["title"])
            r_dis = await client_a.post(
                f"/api/notices/{matching_notice['notice_key']}/dismiss",
                headers=hdr_a,
            )
            assert r_dis.status_code == 200
            r_not2 = await client_a.get("/api/notices")
            assert all(n["notice_key"] != matching_notice["notice_key"] for n in r_not2.json()["notices"])

            # 5. Live policy tightening (dairy added to profile) immediately blocks Saved Dish & Saved Meal!
            await client_a.patch("/api/me", headers=hdr_a, json={"allergens": ["peanut", "dairy"]})
            favs_after = (await client_a.get("/api/favourites")).json()
            assert favs_after["dishes"][0]["dish"]["allowed"] is False
            meals_after = (await client_a.get("/api/saved-meals")).json()
            assert meals_after[0]["eligible_all"] is False
            assert (
                await client_a.post(f"/api/saved-meals/{meal_id}/load", headers=hdr_a, json={"replace": True})
            ).status_code == 422

            # Clean deletions
            assert (await client_a.delete(f"/api/favourites/dish/{dairy_dish['id']}", headers=hdr_a)).status_code == 200
            assert (await client_a.delete(f"/api/saved-meals/{meal_id}", headers=hdr_a)).status_code == 200
            assert (await client_a.delete("/api/recent-searches", headers=hdr_a)).status_code == 200
            assert (await client_a.get("/api/recent-searches")).json() == []

            # 6. Q4 Tamil-English Genie query over live SSE + persisted metadata check
            r_chat = await client_a.post(
                "/api/chat",
                headers=hdr_a,
                json={
                    "message_id": f"q4-{uuid.uuid4().hex[:8]}",
                    "text": "rendu masala dosa verkadalai vendam 400 kulla",
                    "input_mode": "text",
                },
            )
            assert r_chat.status_code == 200
            evs = _parse_sse(r_chat.text)
            deltas = "".join(d.get("delta", "") for e, d in evs if e == "text_delta")
            assert "safe options irukku" in deltas
            conv_id = next(d["conversation_id"] for e, d in evs if e == "message_start")
            hist = (await client_a.get(f"/api/chat?conversation_id={conv_id}")).json()
            asst_msgs = [m for m in hist["messages"] if m["role"] == "assistant"]
            assert asst_msgs[-1]["metadata"]["language"] == "tamil_english"

    _run_async(_scenario())
