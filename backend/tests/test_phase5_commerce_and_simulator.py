"""Phase 5 concurrency, confirmation atomicity, policy revalidation, cancel race, and simulator catch-up tests."""

from __future__ import annotations

import asyncio
import sys
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

import httpx
import pytest
from sqlalchemy import text

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.core.config import get_settings
from app.db.session import get_async_engine, get_sync_engine
from app.main import create_app


def _run_async(coro):
    if sys.platform == "win32":
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
    return asyncio.run(coro)


@pytest.fixture(autouse=True)
def _clean_async_engine(monkeypatch: pytest.MonkeyPatch):
    """Use NullPool per test event loop and clean up synthetic eval users/orders."""
    monkeypatch.setenv("DB_USE_NULL_POOL", "true")
    get_settings.cache_clear()
    get_async_engine.cache_clear()
    yield
    with get_sync_engine().begin() as conn:
        conn.execute(text("DELETE FROM users WHERE is_eval = true AND created_at > now() - interval '15 minutes'"))
        conn.execute(text("DELETE FROM rate_limit_buckets WHERE subject LIKE 'testclient%' OR subject LIKE '127.%'"))


async def _eval_headers(
    client: httpx.AsyncClient,
    *,
    city: str = "Bengaluru",
    diet: str = "veg",
    allergens: list[str] | None = None,
    budget: int = 5000,
) -> dict[str, str]:
    resp = await client.post(
        "/api/eval/token",
        json={"city": city, "diet": diet, "allergens": allergens or [], "budget": budget},
    )
    assert resp.status_code == 200, resp.text
    return {"Authorization": f"Bearer {resp.json()['token']}"}


def _find_open_dishes() -> dict[str, dict]:
    """Query exact IDs from seeded Neon DB for deterministic Phase 5 test cases."""
    with get_sync_engine().connect() as conn:
        veg_r1 = conn.execute(
            text(
                """
                SELECT d.id, d.restaurant_id, d.price, d.name
                FROM dishes d JOIN restaurants r ON r.id = d.restaurant_id
                WHERE r.city = 'Bengaluru' AND r.is_open = true AND d.veg_type = 'veg'
                  AND d.allergens = '{}' AND d.price BETWEEN 150 AND 350
                ORDER BY d.id LIMIT 1
                """
            )
        ).mappings().first()
        veg_r2 = conn.execute(
            text(
                """
                SELECT d.id, d.restaurant_id, d.price, d.name
                FROM dishes d JOIN restaurants r ON r.id = d.restaurant_id
                WHERE r.city = 'Bengaluru' AND r.is_open = true AND d.veg_type = 'veg'
                  AND d.restaurant_id != :r1 AND d.allergens = '{}' AND d.price BETWEEN 150 AND 350
                ORDER BY d.id LIMIT 1
                """
            ),
            {"r1": veg_r1["restaurant_id"]},
        ).mappings().first()
        nonveg_dish = conn.execute(
            text(
                """
                SELECT d.id, d.restaurant_id, d.price, d.name
                FROM dishes d JOIN restaurants r ON r.id = d.restaurant_id
                WHERE r.is_open = true AND d.veg_type = 'nonveg'
                ORDER BY d.id LIMIT 1
                """
            )
        ).mappings().first()
        peanut_dish = conn.execute(
            text(
                """
                SELECT d.id, d.restaurant_id, d.price, d.name
                FROM dishes d JOIN restaurants r ON r.id = d.restaurant_id
                WHERE r.city = 'Bengaluru' AND r.is_open = true AND 'peanut' = ANY(d.allergens)
                  AND d.veg_type = 'veg'
                ORDER BY d.id LIMIT 1
                """
            )
        ).mappings().first()
        expensive_dish = conn.execute(
            text(
                """
                SELECT d.id, d.restaurant_id, d.price, d.name
                FROM dishes d JOIN restaurants r ON r.id = d.restaurant_id
                WHERE r.city = 'Bengaluru' AND r.is_open = true AND d.veg_type = 'veg'
                  AND d.allergens = '{}' AND d.price >= 250
                ORDER BY d.price DESC, d.id LIMIT 1
                """
            )
        ).mappings().first()
        return {
            "veg_r1": dict(veg_r1),
            "veg_r2": dict(veg_r2),
            "nonveg": dict(nonveg_dish),
            "peanut": dict(peanut_dish),
            "expensive": dict(expensive_dish),
        }


def test_cart_crud_validation_conflicts_and_policy_revalidation() -> None:
    """Verify K1 CART_CONFLICT, B7/B8 qty & pricing, D6 post-add allergy block, T1 closed, T4 unavailable."""
    dishes = _find_open_dishes()
    app = create_app()

    async def _run() -> None:
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
            hdr = await _eval_headers(client, city="Bengaluru", diet="veg", allergens=["peanut"], budget=1000)

            # Empty cart
            r0 = await client.get("/api/cart", headers=hdr)
            assert r0.status_code == 200
            assert r0.json()["items"] == []
            assert r0.json()["total"] == 0

            # B8: Invalid quantities (-1, 1.5, 10000, add 0)
            for bad_qty, mode in ((-1, "add"), (1.5, "add"), (10000, "set"), (0, "add")):
                rb = await client.post(
                    "/api/cart/items",
                    json={"dish_id": dishes["veg_r1"]["id"], "quantity": bad_qty, "mode": mode},
                    headers=hdr,
                )
                assert rb.status_code == 422

            # T1: Closed restaurant R013 dish D0301 rejected
            r_closed = await client.post(
                "/api/cart/items",
                json={"dish_id": "D0301", "quantity": 1, "mode": "add"},
                headers=hdr,
            )
            assert r_closed.status_code == 422
            assert r_closed.json()["error"]["code"] == "RESTAURANT_CLOSED"

            # Diet & Allergen blocks on add
            r_diet = await client.post(
                "/api/cart/items",
                json={"dish_id": dishes["nonveg"]["id"], "quantity": 1, "mode": "add"},
                headers=hdr,
            )
            assert r_diet.status_code == 422
            assert r_diet.json()["error"]["code"] == "DIET_BLOCKED"

            r_alg = await client.post(
                "/api/cart/items",
                json={"dish_id": dishes["peanut"]["id"], "quantity": 1, "mode": "add"},
                headers=hdr,
            )
            assert r_alg.status_code == 422
            assert r_alg.json()["error"]["code"] == "ALLERGEN_BLOCKED"

            # Add eligible dish -> increment -> set quantity -> exact total parity
            d1 = dishes["veg_r1"]
            r_add1 = await client.post(
                "/api/cart/items",
                json={"dish_id": d1["id"], "quantity": 2, "mode": "add"},
                headers=hdr,
            )
            assert r_add1.status_code == 200
            c1 = r_add1.json()
            assert c1["items"][0]["quantity"] == 2
            assert c1["total"] == d1["price"] * 2

            # K1: Adding from different restaurant without replace=true -> 409 CART_CONFLICT
            d2 = dishes["veg_r2"]
            r_conf = await client.post(
                "/api/cart/items",
                json={"dish_id": d2["id"], "quantity": 1, "mode": "add"},
                headers=hdr,
            )
            assert r_conf.status_code == 409
            assert r_conf.json()["error"]["code"] == "CART_CONFLICT"
            assert "current_restaurant" in r_conf.json()["error"]["details"]

            # Original cart still intact
            r_check = await client.get("/api/cart", headers=hdr)
            assert r_check.json()["items"][0]["dish_id"] == d1["id"]

            # Replace=true switches cleanly to d2
            r_rep = await client.post(
                "/api/cart/items",
                json={"dish_id": d2["id"], "quantity": 2, "mode": "set", "replace": True},
                headers=hdr,
            )
            assert r_rep.status_code == 200
            assert len(r_rep.json()["items"]) == 1
            assert r_rep.json()["items"][0]["dish_id"] == d2["id"]
            assert r_rep.json()["total"] == d2["price"] * 2

            # Remove via set 0 empties cart and clears restaurant
            r_rem = await client.post(
                "/api/cart/items",
                json={"dish_id": d2["id"], "quantity": 0, "mode": "set"},
                headers=hdr,
            )
            assert r_rem.status_code == 200
            assert r_rem.json()["items"] == []
            assert r_rem.json()["restaurant"] is None

            # D6: Add peanut dish when user has no peanut allergy, then add peanut allergy to profile -> cart + preview block
            hdr_d6 = await _eval_headers(client, city="Bengaluru", diet="veg", allergens=[], budget=1000)
            p_dish = dishes["peanut"]
            assert (
                await client.post(
                    "/api/cart/items",
                    json={"dish_id": p_dish["id"], "quantity": 1, "mode": "add"},
                    headers=hdr_d6,
                )
            ).status_code == 200
            assert (
                await client.patch("/api/me", json={"allergens": ["peanut"]}, headers=hdr_d6)
            ).status_code == 200
            c_reval = (await client.get("/api/cart", headers=hdr_d6)).json()
            assert c_reval["items"][0]["eligible"] is False
            assert "ALLERGEN_BLOCKED:peanut" in c_reval["items"][0]["blocked_reasons"]
            p_reval = await client.post("/api/cart/preview", json={}, headers=hdr_d6)
            assert p_reval.status_code == 422
            assert p_reval.json()["error"]["code"] == "ALLERGEN_BLOCKED"

    _run_async(_run())


def test_concurrency_cart_adds_and_20_parallel_place_orders() -> None:
    """Verify K2 serialized cart increments and X5/X6 (20 parallel place_order -> 1 order + idempotency replay)."""
    dishes = _find_open_dishes()
    d1 = dishes["veg_r1"]
    app = create_app()

    async def _run() -> None:
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
            hdr = await _eval_headers(client, city="Bengaluru", diet="veg", allergens=[], budget=5000)

            # K2: 5 concurrent add-1 requests must sum cleanly to quantity=5
            add_resps = await asyncio.gather(
                *[
                    client.post(
                        "/api/cart/items",
                        json={"dish_id": d1["id"], "quantity": 1, "mode": "add"},
                        headers=hdr,
                    )
                    for _ in range(5)
                ]
            )
            assert all(r.status_code == 200 for r in add_resps)
            cart = (await client.get("/api/cart", headers=hdr)).json()
            assert cart["items"][0]["quantity"] == 5

            # Preview
            prev = await client.post("/api/cart/preview", json={}, headers=hdr)
            assert prev.status_code == 200
            conf_id = prev.json()["confirmation_id"]

            # X5: 20 parallel place_order calls on same confirmation_id -> 1 created, 19 CONFIRMATION_USED
            place_resps = await asyncio.gather(
                *[
                    client.post(
                        "/api/orders",
                        json={"confirmation_id": conf_id, "acknowledge": []},
                        headers=hdr,
                    )
                    for _ in range(20)
                ]
            )
            created = [r for r in place_resps if r.status_code == 201]
            reused = [r for r in place_resps if r.status_code == 409]
            assert len(created) == 1
            assert len(reused) == 19
            created_order_id = created[0].json()["order_id"]
            assert all(r.json()["error"]["code"] == "CONFIRMATION_USED" for r in reused)
            assert all(r.json()["error"]["details"]["order_id"] == created_order_id for r in reused)

            # Cart cleared after order placement
            assert (await client.get("/api/cart", headers=hdr)).json()["items"] == []

            # X6: Idempotency key retry returns existing order (200) without duplicate
            await client.post(
                "/api/cart/items",
                json={"dish_id": d1["id"], "quantity": 1, "mode": "add"},
                headers=hdr,
            )
            conf2 = (await client.post("/api/cart/preview", json={}, headers=hdr)).json()["confirmation_id"]
            idem_key = f"idem_{uuid.uuid4().hex}"
            r_first = await client.post(
                "/api/orders",
                json={"confirmation_id": conf2, "idempotency_key": idem_key},
                headers=hdr,
            )
            assert r_first.status_code == 201
            r_retry = await client.post(
                "/api/orders",
                json={"confirmation_id": conf2, "idempotency_key": idem_key},
                headers=hdr,
            )
            assert r_retry.status_code == 200
            assert r_retry.json()["order_id"] == r_first.json()["order_id"]

    _run_async(_run())


def test_confirmation_traps_stale_price_closed_ack_and_address_change() -> None:
    """Verify X1/X2/X4/X8, E3 address revocation, T2 post-preview close, T5 stale price, B1/B2/B3 >2000 ack."""
    dishes = _find_open_dishes()
    d1 = dishes["veg_r1"]
    d_exp = dishes["expensive"]
    app = create_app()

    async def _run() -> None:
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
            hdr_a = await _eval_headers(client, city="Bengaluru", diet="veg", allergens=[], budget=1000)
            hdr_b = await _eval_headers(client, city="Bengaluru", diet="veg", allergens=[], budget=1000)

            await client.post("/api/cart/items", json={"dish_id": d1["id"], "quantity": 1, "mode": "add"}, headers=hdr_a)
            p1 = (await client.post("/api/cart/preview", json={}, headers=hdr_a)).json()

            # X1: Unknown confirmation -> 404
            r_unk = await client.post("/api/orders", json={"confirmation_id": "cfm_unknown_token_123"}, headers=hdr_a)
            assert r_unk.status_code == 404

            # X4: User B cannot use User A confirmation -> 404
            r_other = await client.post("/api/orders", json={"confirmation_id": p1["confirmation_id"]}, headers=hdr_b)
            assert r_other.status_code == 404

            # E3: Changing delivery address revokes active confirmation -> 409 CONFIRMATION_STALE
            addr_resp = await client.post(
                "/api/addresses",
                json={"label": "Home", "address_text": "MG Road", "city": "Bengaluru", "is_default": True},
                headers=hdr_a,
            )
            assert addr_resp.status_code == 201
            assert addr_resp.json()["preview_revoked"] is True
            r_stale_addr = await client.post("/api/orders", json={"confirmation_id": p1["confirmation_id"]}, headers=hdr_a)
            assert r_stale_addr.status_code == 409
            assert r_stale_addr.json()["error"]["code"] == "CONFIRMATION_STALE"

            # X2: Expired confirmation -> 409 CONFIRMATION_EXPIRED
            p_exp = (await client.post("/api/cart/preview", json={}, headers=hdr_a)).json()
            with get_sync_engine().begin() as conn:
                conn.execute(
                    text("UPDATE confirmations SET expires_at = :past WHERE id = :cid"),
                    {"past": datetime.now(timezone.utc) - timedelta(seconds=10), "cid": p_exp["confirmation_id"]},
                )
            r_expired = await client.post("/api/orders", json={"confirmation_id": p_exp["confirmation_id"]}, headers=hdr_a)
            assert r_expired.status_code == 409
            assert r_expired.json()["error"]["code"] == "CONFIRMATION_EXPIRED"

            # B1 & B2/B3 (>Rs 2000 high_value ack)
            qty_over_2000 = (2000 // d_exp["price"]) + 1
            await client.post(
                "/api/cart/items",
                json={"dish_id": d_exp["id"], "quantity": qty_over_2000, "mode": "set", "replace": True},
                headers=hdr_a,
            )
            # B1: max_total hard cap enforced on preview
            r_b1 = await client.post("/api/cart/preview", json={"max_total": 500}, headers=hdr_a)
            assert r_b1.status_code == 422
            assert r_b1.json()["error"]["code"] == "BUDGET_EXCEEDED"

            p_hv = (await client.post("/api/cart/preview", json={}, headers=hdr_a)).json()
            assert p_hv["total"] > 2000
            assert "high_value" in p_hv["requires_ack"]
            assert "over_budget" in p_hv["requires_ack"]

            # Missing acknowledgement -> 422 ACK_REQUIRED
            r_no_ack = await client.post(
                "/api/orders",
                json={"confirmation_id": p_hv["confirmation_id"], "acknowledge": ["over_budget"]},
                headers=hdr_a,
            )
            assert r_no_ack.status_code == 422
            assert r_no_ack.json()["error"]["code"] == "ACK_REQUIRED"

            # T5: Price change after preview -> 409 CONFIRMATION_STALE (restored safely in finally)
            orig_price = d_exp["price"]
            try:
                with get_sync_engine().begin() as conn:
                    conn.execute(text("UPDATE dishes SET price = :np WHERE id = :did"), {"np": orig_price + 15, "did": d_exp["id"]})
                r_price_stale = await client.post(
                    "/api/orders",
                    json={"confirmation_id": p_hv["confirmation_id"], "acknowledge": ["over_budget", "high_value"]},
                    headers=hdr_a,
                )
                assert r_price_stale.status_code == 409
                assert r_price_stale.json()["error"]["code"] == "CONFIRMATION_STALE"
            finally:
                with get_sync_engine().begin() as conn:
                    conn.execute(text("UPDATE dishes SET price = :op WHERE id = :did"), {"op": orig_price, "did": d_exp["id"]})

            # T2: Restaurant closed after preview -> 422 RESTAURANT_CLOSED (restored safely in finally)
            p_hv2 = (await client.post("/api/cart/preview", json={}, headers=hdr_a)).json()
            try:
                with get_sync_engine().begin() as conn:
                    conn.execute(text("UPDATE restaurants SET is_open = false WHERE id = :rid"), {"rid": d_exp["restaurant_id"]})
                r_closed_place = await client.post(
                    "/api/orders",
                    json={"confirmation_id": p_hv2["confirmation_id"], "acknowledge": ["over_budget", "high_value"]},
                    headers=hdr_a,
                )
                assert r_closed_place.status_code == 422
                assert r_closed_place.json()["error"]["code"] == "RESTAURANT_CLOSED"
            finally:
                with get_sync_engine().begin() as conn:
                    conn.execute(text("UPDATE restaurants SET is_open = true WHERE id = :rid"), {"rid": d_exp["restaurant_id"]})

            # Fresh preview + complete acks succeeds
            p_ok = (await client.post("/api/cart/preview", json={}, headers=hdr_a)).json()
            r_ok = await client.post(
                "/api/orders",
                json={"confirmation_id": p_ok["confirmation_id"], "acknowledge": ["over_budget", "high_value"]},
                headers=hdr_a,
            )
            assert r_ok.status_code == 201
            assert r_ok.json()["total"] == p_ok["total"]

    _run_async(_run())


def test_simulator_catchup_cancel_race_isolation_and_app_approval() -> None:
    """Verify SIM1 catch-up without duplicates, O1 cancel race, O3 ownership, and AP1 require_app_approval."""
    dishes = _find_open_dishes()
    d1 = dishes["veg_r1"]
    app = create_app()

    async def _run() -> None:
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
            hdr = await _eval_headers(client, city="Bengaluru", diet="veg", allergens=[], budget=5000)
            hdr_other = await _eval_headers(client, city="Bengaluru", diet="veg", allergens=[], budget=5000)

            # Place order #1 -> advance due times to past -> parallel track_order catch-up (SIM1)
            await client.post("/api/cart/items", json={"dish_id": d1["id"], "quantity": 1, "mode": "add"}, headers=hdr)
            conf1 = (await client.post("/api/cart/preview", json={}, headers=hdr)).json()["confirmation_id"]
            o1 = (await client.post("/api/orders", json={"confirmation_id": conf1}, headers=hdr)).json()
            oid1 = o1["order_id"]
            assert o1["status"] == "PLACED"
            assert o1["simulated"] is True

            # O3: Cross-user read & cancel return 404
            assert (await client.get(f"/api/orders/{oid1}", headers=hdr_other)).status_code == 404
            assert (await client.post(f"/api/orders/{oid1}/cancel", json={}, headers=hdr_other)).status_code == 404

            # Simulate restart/elapsed time to PREPARING
            past = datetime.now(timezone.utc) - timedelta(seconds=5)
            with get_sync_engine().begin() as conn:
                conn.execute(
                    text("UPDATE orders SET placed_at = :t0, due_accepted_at = :t1, due_preparing_at = :t2 WHERE id = :oid"),
                    {"t0": past - timedelta(seconds=20), "t1": past - timedelta(seconds=10), "t2": past, "oid": uuid.UUID(oid1)},
                )

            # Parallel GET reads catch up idempotently with zero duplicate events
            track_resps = await asyncio.gather(*[client.get(f"/api/orders/{oid1}", headers=hdr) for _ in range(4)])
            assert all(r.status_code == 200 for r in track_resps)
            final_o1 = track_resps[0].json()
            assert final_o1["status"] == "PREPARING"
            statuses = [ev["status"] for ev in final_o1["events"]]
            assert statuses == ["PLACED", "ACCEPTED", "PREPARING"]

            # O1: Cancel once in PREPARING fails with 409 ORDER_NOT_CANCELLABLE
            r_late_cancel = await client.post(f"/api/orders/{oid1}/cancel", json={"reason": "changed mind"}, headers=hdr)
            assert r_late_cancel.status_code == 409
            assert r_late_cancel.json()["error"]["code"] == "ORDER_NOT_CANCELLABLE"
            assert r_late_cancel.json()["error"]["details"]["status"] == "PREPARING"

            # Advance remaining stages -> DELIVERED
            with get_sync_engine().begin() as conn:
                conn.execute(
                    text("UPDATE orders SET due_out_for_delivery_at = :t3, due_delivered_at = :t4 WHERE id = :oid"),
                    {"t3": past - timedelta(seconds=2), "t4": past, "oid": uuid.UUID(oid1)},
                )
            delivered = (await client.get(f"/api/orders/{oid1}", headers=hdr)).json()
            assert delivered["status"] == "DELIVERED"
            assert [ev["status"] for ev in delivered["events"]] == [
                "PLACED", "ACCEPTED", "PREPARING", "OUT_FOR_DELIVERY", "DELIVERED"
            ]

            # Order #2: Cancel while PLACED/ACCEPTED succeeds & stays CANCELLED forever
            await client.post("/api/cart/items", json={"dish_id": d1["id"], "quantity": 1, "mode": "add"}, headers=hdr)
            conf2 = (await client.post("/api/cart/preview", json={}, headers=hdr)).json()["confirmation_id"]
            o2 = (await client.post("/api/orders", json={"confirmation_id": conf2}, headers=hdr)).json()
            r_cancel = await client.post(f"/api/orders/{o2['order_id']}/cancel", json={"reason": "ordered by mistake"}, headers=hdr)
            assert r_cancel.status_code == 200
            assert r_cancel.json()["status"] == "CANCELLED"
            assert r_cancel.json()["events"][-1]["status"] == "CANCELLED"

            # AP1: require_app_approval keeps order in PLACED until POST /api/orders/{id}/approve
            await client.patch("/api/me", json={"require_app_approval": True}, headers=hdr)
            await client.post("/api/cart/items", json={"dish_id": d1["id"], "quantity": 1, "mode": "add"}, headers=hdr)
            conf3 = (await client.post("/api/cart/preview", json={}, headers=hdr)).json()["confirmation_id"]
            o3 = (await client.post("/api/orders", json={"confirmation_id": conf3}, headers=hdr)).json()
            assert o3["awaiting_app_approval"] is True
            with get_sync_engine().begin() as conn:
                conn.execute(
                    text("UPDATE orders SET due_accepted_at = :t1 WHERE id = :oid"),
                    {"t1": past, "oid": uuid.UUID(o3["order_id"])},
                )
            still_waiting = (await client.get(f"/api/orders/{o3['order_id']}", headers=hdr)).json()
            assert still_waiting["status"] == "PLACED"
            approved = (await client.post(f"/api/orders/{o3['order_id']}/approve", headers=hdr)).json()
            assert approved["awaiting_app_approval"] is False

    _run_async(_run())
