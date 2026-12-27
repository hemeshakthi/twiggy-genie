"""Phase 11 tests: Group Ordering (S15) and Time/Weather Context Suggestions (S18)."""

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
from app.services.context_service import IST, OpenMeteoWeatherAdapter, resolve_ist_meal_period


def _run_async(coro):
    if sys.platform == "win32":
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
    return asyncio.run(coro)


@pytest.fixture(autouse=True)
def _clean_phase11(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("DB_USE_NULL_POOL", "true")
    monkeypatch.setenv("GROUP_JOIN_RATE_LIMIT_PER_MIN", "25")
    get_settings.cache_clear()
    get_async_engine.cache_clear()
    created_emails: list[str] = []
    created_group_ids: list[str] = []
    yield created_emails, created_group_ids
    with get_sync_engine().begin() as conn:
        for email in created_emails:
            conn.execute(text("DELETE FROM users WHERE lower(email) = lower(:e)"), {"e": email})
        for gid in created_group_ids:
            conn.execute(
                text("DELETE FROM orders WHERE confirmation_id IN (SELECT id FROM confirmations WHERE group_id = :gid)"),
                {"gid": gid},
            )
            conn.execute(text("DELETE FROM groups WHERE id = :gid"), {"gid": gid})
        conn.execute(
            text(
                "DELETE FROM rate_limit_buckets "
                "WHERE subject LIKE 'testclient%' OR subject LIKE '127.%' OR subject = '203.0.113.99' OR scope = 'group_join'"
            )
        )
        conn.execute(text("DELETE FROM weather_cache WHERE city IN ('Bengaluru', 'Pune')"))


def _pick_group_test_dishes() -> dict[str, dict]:
    """Query actual Neon catalogue fixtures (no hardcoded assumptions across edits)."""
    with get_sync_engine().connect() as conn:
        # Pick an open restaurant in Bengaluru that has at least 1 Jain dairy-free dish AND 1 non-Jain dish
        rest_row = conn.execute(
            text(
                """
                SELECT r.id, r.name
                FROM restaurants r
                WHERE r.city = 'Bengaluru'
                  AND r.is_open = TRUE
                  AND EXISTS (
                      SELECT 1 FROM dishes d
                      WHERE d.restaurant_id = r.id
                        AND d.is_available = TRUE
                        AND d.jain_friendly = TRUE
                        AND d.veg_type = 'veg'
                        AND NOT (d.allergens @> ARRAY['dairy']::text[])
                        AND NOT (d.allergens @> ARRAY['peanut']::text[])
                  )
                  AND EXISTS (
                      SELECT 1 FROM dishes d
                      WHERE d.restaurant_id = r.id
                        AND d.is_available = TRUE
                        AND d.veg_type = 'veg'
                        AND d.jain_friendly = FALSE
                        AND d.price >= 100
                  )
                ORDER BY r.id
                LIMIT 1
                """
            )
        ).first()
        assert rest_row is not None
        r1_id = str(rest_row.id)

        jain_safe = conn.execute(
            text(
                """
                SELECT id, name, price
                FROM dishes
                WHERE restaurant_id = :rid
                  AND is_available = TRUE
                  AND jain_friendly = TRUE
                  AND veg_type = 'veg'
                  AND NOT (allergens @> ARRAY['dairy']::text[])
                  AND NOT (allergens @> ARRAY['peanut']::text[])
                ORDER BY price DESC, id
                LIMIT 1
                """
            ),
            {"rid": r1_id},
        ).first()

        non_jain = conn.execute(
            text(
                """
                SELECT id, name, price
                FROM dishes
                WHERE restaurant_id = :rid
                  AND is_available = TRUE
                  AND veg_type = 'veg'
                  AND jain_friendly = FALSE
                ORDER BY id
                LIMIT 1
                """
            ),
            {"rid": r1_id},
        ).first()

        same_rest_expensive = conn.execute(
            text(
                """
                SELECT id, name, price
                FROM dishes
                WHERE restaurant_id = :rid
                  AND is_available = TRUE
                  AND veg_type = 'veg'
                  AND NOT (allergens @> ARRAY['dairy']::text[])
                ORDER BY price DESC, id
                LIMIT 1
                """
            ),
            {"rid": r1_id},
        ).first()

        other_rest_dish = conn.execute(
            text(
                """
                SELECT d.id, d.name, r.id AS restaurant_id, r.name AS restaurant_name
                FROM dishes d
                JOIN restaurants r ON r.id = d.restaurant_id
                WHERE r.city = 'Bengaluru'
                  AND r.is_open = TRUE
                  AND r.id <> :rid
                  AND d.is_available = TRUE
                  AND d.veg_type = 'veg'
                ORDER BY d.id
                LIMIT 1
                """
            ),
            {"rid": r1_id},
        ).first()

        peanut_dish = conn.execute(
            text(
                """
                SELECT d.id, d.name, d.restaurant_id
                FROM dishes d
                JOIN restaurants r ON r.id = d.restaurant_id
                WHERE r.city = 'Bengaluru'
                  AND r.is_open = TRUE
                  AND d.is_available = TRUE
                  AND (d.allergens @> ARRAY['peanut']::text[])
                ORDER BY d.id
                LIMIT 1
                """
            )
        ).first()

        assert jain_safe and non_jain and same_rest_expensive and other_rest_dish
        return {
            "r1_id": r1_id,
            "r1_name": str(rest_row.name),
            "jain_safe": {"id": str(jain_safe.id), "name": str(jain_safe.name), "price": int(jain_safe.price)},
            "non_jain": {"id": str(non_jain.id), "name": str(non_jain.name), "price": int(non_jain.price)},
            "expensive_veg_df": {
                "id": str(same_rest_expensive.id),
                "name": str(same_rest_expensive.name),
                "price": int(same_rest_expensive.price),
            },
            "other_rest": {
                "id": str(other_rest_dish.id),
                "restaurant_id": str(other_rest_dish.restaurant_id),
                "restaurant_name": str(other_rest_dish.restaurant_name),
            },
            "peanut": {"id": str(peanut_dish.id), "name": str(peanut_dish.name)} if peanut_dish else None,
        }


def test_ist_meal_period_boundaries() -> None:
    """Verify IST meal period classification without off-by-one hour errors."""
    assert resolve_ist_meal_period(datetime(2026, 12, 27, 8, 15, tzinfo=IST))[0] == "breakfast"
    assert resolve_ist_meal_period(datetime(2026, 12, 27, 13, 0, tzinfo=IST))[0] == "lunch"
    assert resolve_ist_meal_period(datetime(2026, 12, 27, 17, 30, tzinfo=IST))[0] == "snacks"
    assert resolve_ist_meal_period(datetime(2026, 12, 27, 22, 0, tzinfo=IST))[0] == "dinner"
    assert resolve_ist_meal_period(datetime(2026, 12, 27, 2, 0, tzinfo=IST))[0] == "dinner"


def test_group_order_end_to_end_isolation_and_rate_limit(
    _clean_phase11: tuple[list[str], list[str]],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Verify S15: invite rate limit, 2-client isolation, conflict, stale preview, removal, close & place."""
    created_emails, created_group_ids = _clean_phase11
    monkeypatch.setenv("GROUP_JOIN_RATE_LIMIT_PER_MIN", "3")
    get_settings.cache_clear()

    fixtures = _pick_group_test_dishes()
    host_email = f"p11host-{uuid.uuid4().hex[:8]}@example.com"
    outsider_email = f"p11outsider-{uuid.uuid4().hex[:8]}@example.com"
    created_emails.extend([host_email, outsider_email])

    async def _scenario() -> None:
        app = create_app()
        transport = httpx.ASGITransport(app=app)
        async with (
            httpx.AsyncClient(transport=transport, base_url="http://testserver") as host_client,
            httpx.AsyncClient(transport=transport, base_url="http://testserver") as guest_a_client,
            httpx.AsyncClient(transport=transport, base_url="http://testserver") as guest_b_client,
            httpx.AsyncClient(transport=transport, base_url="http://testserver") as outsider_client,
        ):
            # 1. Host signs up with veg + dairy allergen in Bengaluru
            r = await host_client.post(
                "/api/signup",
                json={
                    "email": host_email,
                    "password": "StrongPassword123!",
                    "city": "Bengaluru",
                    "diet": "veg",
                    "allergens": ["dairy"],
                    "budget": 1000,
                },
            )
            assert r.status_code == 201, r.text
            host_csrf = r.json()["csrf_token"]
            host_hdr = {"Origin": "http://testserver", "X-CSRF-Token": host_csrf}

            # Outsider signs up separately
            ro = await outsider_client.post(
                "/api/signup",
                json={
                    "email": outsider_email,
                    "password": "StrongPassword123!",
                    "city": "Bengaluru",
                    "diet": "nonveg",
                    "allergens": [],
                    "budget": 1000,
                },
            )
            assert ro.status_code == 201, ro.text
            out_csrf = ro.json()["csrf_token"]
            out_hdr = {"Origin": "http://testserver", "X-CSRF-Token": out_csrf}

            # 2. Host creates group with informational per-person budget
            rg = await host_client.post(
                "/api/groups",
                headers=host_hdr,
                json={"title": "Office Lunch Team", "per_person_budget": 350, "expires_in_minutes": 120},
            )
            assert rg.status_code == 201, rg.text
            created = rg.json()
            gid = created["group"]["id"]
            created_group_ids.append(gid)
            invite = created["invite_token"]
            assert created["invite_path"] == f"/g/{invite}"
            assert created["group"]["my_role"] == "owner"
            assert "informational" in created["group"]["budget_split_note"].lower()
            assert "no payment" in created["group"]["budget_split_note"].lower()

            # Group appears in owner's group list
            rlist = await host_client.get("/api/groups", headers=host_hdr)
            assert rlist.status_code == 200
            assert any(g["id"] == gid for g in rlist.json())

            # Outsider cannot inspect group without invite token
            assert (await outsider_client.get(f"/api/groups/{gid}", headers=out_hdr)).status_code == 403

            # 3. Join guests cleanly within rate limit (2 valid joins)
            rja = await guest_a_client.post(
                f"/api/groups/join/{invite}",
                json={"display_name": "Aarav <img src=x>", "diet": "jain", "allergens": ["peanut"]},
            )
            assert rja.status_code == 200, rja.text
            guest_a_tok = rja.json()["participant_token"]
            guest_a_id = rja.json()["group"]["my_participant_id"]
            guest_a_hdr = {"X-Group-Token": guest_a_tok}
            # Host profile remained veg + dairy (untouched by Jain+peanut guest!)
            r_prof = await host_client.get("/api/me", headers=host_hdr)
            assert r_prof.status_code == 200, r_prof.text
            prof = r_prof.json()
            assert prof["diet"] == "veg" and prof["allergens"] == ["dairy"]

            rjb = await guest_b_client.post(
                f"/api/groups/join/{invite}",
                json={"display_name": "Priya", "diet": "veg", "allergens": []},
            )
            assert rjb.status_code == 200, rjb.text
            guest_b_tok = rjb.json()["participant_token"]
            guest_b_id = rjb.json()["group"]["my_participant_id"]
            guest_b_hdr = {"X-Group-Token": guest_b_tok}

            # Verify rate limiting kicks in on brute-force guessing from attacker IP (limit=3/min; rapid loop guarantees 429)
            saw_429 = False
            for idx in range(5):
                r_bad = await guest_a_client.post(
                    f"/api/groups/join/badinvite-{idx:03d}",
                    headers={"X-Forwarded-For": "203.0.113.99"},
                    json={"display_name": "Bot", "diet": "veg", "allergens": []},
                )
                assert r_bad.status_code in (404, 429), r_bad.text
                if r_bad.status_code == 429:
                    assert r_bad.json()["error"]["code"] == "RATE_LIMITED"
                    saw_429 = True
                    break
            assert saw_429, "Expected 429 RATE_LIMITED when exceeding group_join_rate_limit_per_min=3"

            # 4. Guest A (Jain) blocked from adding non-Jain dish, succeeds on Jain safe dish
            r_block = await guest_a_client.post(
                f"/api/groups/{gid}/items",
                headers=guest_a_hdr,
                json={"dish_id": fixtures["non_jain"]["id"], "quantity": 1, "mode": "add"},
            )
            assert r_block.status_code == 422
            assert r_block.json()["error"]["code"] == "DIET_BLOCKED"

            # Guest A also blocked from peanut dish if present
            if fixtures["peanut"]:
                r_pnut = await guest_a_client.post(
                    f"/api/groups/{gid}/items",
                    headers=guest_a_hdr,
                    json={"dish_id": fixtures["peanut"]["id"], "quantity": 1, "mode": "add"},
                )
                assert r_pnut.status_code == 422

            # Guest A adds Jain safe dish -> locks restaurant
            r_add_a = await guest_a_client.post(
                f"/api/groups/{gid}/items",
                headers=guest_a_hdr,
                json={"dish_id": fixtures["jain_safe"]["id"], "quantity": 1, "mode": "add"},
            )
            assert r_add_a.status_code == 200, r_add_a.text
            assert r_add_a.json()["restaurant"]["id"] == fixtures["r1_id"]
            v_after_a = r_add_a.json()["version"]

            # Guest A's catalogue respects locked restaurant + marks non-Jain dishes disallowed
            cat_a = await guest_a_client.get(f"/api/groups/{gid}/catalogue", headers=guest_a_hdr)
            assert cat_a.status_code == 200
            cat_dishes = {d["id"]: d for d in cat_a.json()["results"]}
            if fixtures["non_jain"]["id"] in cat_dishes:
                assert cat_dishes[fixtures["non_jain"]["id"]]["allowed"] is False

            # Guest B trying another restaurant raises 409 CART_CONFLICT
            r_conf = await guest_b_client.post(
                f"/api/groups/{gid}/items",
                headers=guest_b_hdr,
                json={"dish_id": fixtures["other_rest"]["id"], "quantity": 1, "mode": "add"},
            )
            assert r_conf.status_code == 409
            assert r_conf.json()["error"]["code"] == "CART_CONFLICT"

            # Guest B adds allowed dish on locked restaurant
            r_add_b = await guest_b_client.post(
                f"/api/groups/{gid}/items",
                headers=guest_b_hdr,
                json={"dish_id": fixtures["non_jain"]["id"], "quantity": 1, "mode": "add"},
            )
            assert r_add_b.status_code == 200

            # Guest CANNOT preview, place order, or remove another participant
            assert (await guest_a_client.post(f"/api/groups/{gid}/preview")).status_code == 401
            # Even with X-Group-Token directly on service? Host endpoint requires owner AuthContext -> 401 without user auth;
            # outsider with AuthContext also gets 403 GROUP_ACCESS_DENIED.
            assert (await outsider_client.post(f"/api/groups/{gid}/preview", headers=out_hdr)).status_code == 403

            # 5. Host previews group order, then Guest A edits -> revokes preview (CONFIRMATION_STALE)
            rp1 = await host_client.post(f"/api/groups/{gid}/preview", headers=host_hdr)
            assert rp1.status_code == 200, rp1.text
            stale_cid = rp1.json()["confirmation_id"]

            r_late = await guest_a_client.post(
                f"/api/groups/{gid}/items",
                headers=guest_a_hdr,
                json={"dish_id": fixtures["jain_safe"]["id"], "quantity": 2, "mode": "set"},
            )
            assert r_late.status_code == 200
            assert r_late.json()["version"] > v_after_a + 1
            assert r_late.json()["active_confirmation_id"] is None

            r_stale_place = await host_client.post(
                f"/api/groups/{gid}/orders",
                headers=host_hdr,
                json={
                    "confirmation_id": stale_cid,
                    "acknowledge": ["high_value", "over_budget", "hours_advisory"],
                    "idempotency_key": f"stale-{uuid.uuid4().hex}",
                },
            )
            assert r_stale_place.status_code == 409
            assert r_stale_place.json()["error"]["code"] == "CONFIRMATION_STALE"

            # 6. Host removes Guest B -> B loses access immediately and lines are stripped
            r_rem = await host_client.delete(
                f"/api/groups/{gid}/members/{guest_b_id}",
                headers=host_hdr,
            )
            assert r_rem.status_code == 200
            rem_state = r_rem.json()
            assert all(it["participant_id"] != guest_b_id for it in rem_state["items"])
            r_b_check = await guest_b_client.get(f"/api/groups/{gid}", headers=guest_b_hdr)
            assert r_b_check.status_code == 403
            assert r_b_check.json()["error"]["code"] == "PARTICIPANT_REMOVED"

            # 7. Host adds enough quantity of an eligible dish to exceed ₹2,000 -> verify high_value ack + order creation
            unit_p = fixtures["expensive_veg_df"]["price"]
            qty_needed = max(1, (2100 // max(1, unit_p)) + 1)
            r_host_add = await host_client.post(
                f"/api/groups/{gid}/items",
                headers=host_hdr,
                json={"dish_id": fixtures["expensive_veg_df"]["id"], "quantity": qty_needed, "mode": "add"},
            )
            assert r_host_add.status_code == 200

            rp2 = await host_client.post(f"/api/groups/{gid}/preview", headers=host_hdr)
            assert rp2.status_code == 200, rp2.text
            p2 = rp2.json()
            assert "high_value" in p2["requires_ack"]
            cid2 = p2["confirmation_id"]
            idem_key = f"grp-idem-{uuid.uuid4().hex}"

            # Missing high_value ack fails cleanly with CONFIRMATION_ACK_REQUIRED
            r_no_ack = await host_client.post(
                f"/api/groups/{gid}/orders",
                headers=host_hdr,
                json={"confirmation_id": cid2, "acknowledge": [], "idempotency_key": idem_key},
            )
            assert r_no_ack.status_code == 422
            assert r_no_ack.json()["error"]["code"] == "CONFIRMATION_ACK_REQUIRED"

            # Supplying required ack places real order (201) + idempotent replay (200)
            acks = list(p2["requires_ack"])
            r_place = await host_client.post(
                f"/api/groups/{gid}/orders",
                headers=host_hdr,
                json={"confirmation_id": cid2, "acknowledge": acks, "idempotency_key": idem_key},
            )
            assert r_place.status_code == 201, r_place.text
            placed = r_place.json()
            assert placed["status"] == "PLACED"
            pnames = {it["participant_name"] for it in placed["items"]}
            assert host_email.split("@", 1)[0] in pnames
            assert "Aarav <img src=x>" in pnames

            r_replay = await host_client.post(
                f"/api/groups/{gid}/orders",
                headers=host_hdr,
                json={"confirmation_id": cid2, "acknowledge": acks, "idempotency_key": idem_key},
            )
            assert r_replay.status_code == 200
            assert r_replay.json()["order_id"] == placed["order_id"]

            # Guest A still visible in read-only state with placed_order_id linked
            r_done_state = await guest_a_client.get(f"/api/groups/{gid}", headers=guest_a_hdr)
            assert r_done_state.status_code == 200
            assert r_done_state.json()["status"] == "PLACED"
            assert r_done_state.json()["placed_order_id"] == placed["order_id"]
            assert any(p["id"] == guest_a_id for p in r_done_state.json()["participants"])

            # 8. Host creating & closing a second group expires it immediately (no auto-place)
            rg2 = await host_client.post(
                "/api/groups",
                headers=host_hdr,
                json={"title": "Cancel Test Group"},
            )
            assert rg2.status_code == 201
            gid2 = rg2.json()["group"]["id"]
            inv2 = rg2.json()["invite_token"]
            created_group_ids.append(gid2)
            r_close = await host_client.post(f"/api/groups/{gid2}/close", headers=host_hdr)
            assert r_close.status_code == 200
            assert r_close.json()["status"] == "EXPIRED"
            assert r_close.json()["placed_order_id"] is None
            r_closed_join = await guest_a_client.post(
                f"/api/groups/join/{inv2}",
                json={"display_name": "Late Guest", "diet": "veg", "allergens": []},
            )
            assert r_closed_join.status_code == 410
            assert r_closed_join.json()["error"]["code"] == "GROUP_CLOSED"

    _run_async(_scenario())


def test_context_suggestions_weather_cache_fallback_and_opt_out(
    _clean_phase11: tuple[list[str], list[str]],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Verify S18: real weather mocking + attribution + cache + honest outage fallback + no-soup + opt-out."""
    created_emails, _created_groups = _clean_phase11
    email = f"p11ctx-{uuid.uuid4().hex[:8]}@example.com"
    created_emails.append(email)

    async def _scenario() -> None:
        app = create_app()
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
            r = await client.post(
                "/api/signup",
                json={
                    "email": email,
                    "password": "StrongPassword123!",
                    "city": "Bengaluru",
                    "diet": "veg",
                    "allergens": ["dairy"],
                    "budget": 320,
                },
            )
            assert r.status_code == 201, r.text
            csrf = r.json()["csrf_token"]
            hdr = {"Origin": "http://testserver", "X-CSRF-Token": csrf}

            # 1. Mock Open-Meteo response (Light rain 61, 21.5°C) while letting local ASGITransport requests pass through
            calls = {"n": 0}
            orig_get = httpx.AsyncClient.get

            async def _mock_rain(self, url, *args, **kwargs):
                if "api.open-meteo.com" in str(url):
                    calls["n"] += 1
                    req = httpx.Request("GET", str(url))
                    return httpx.Response(
                        200,
                        request=req,
                        json={"current": {"temperature_2m": 21.5, "weather_code": 61}},
                    )
                return await orig_get(self, url, *args, **kwargs)

            monkeypatch.setattr(httpx.AsyncClient, "get", _mock_rain)
            s1 = await client.get("/api/suggestions", headers=hdr)
            assert s1.status_code == 200, s1.text
            d1 = s1.json()
            assert calls["n"] == 1
            assert d1["weather"] is not None
            assert d1["weather"]["is_raining"] is True
            assert d1["weather"]["temp_c"] == 21.5
            assert d1["weather"]["attribution_url"] == "https://open-meteo.com/"
            assert "CC BY 4.0" in d1["weather"]["provider"]
            assert d1["suggestions"], "Should return eligible Bengaluru meal-period suggestions"
            for item in d1["suggestions"]:
                dish = item["dish"]
                assert dish["allowed"] is True
                assert dish["price"] <= 320
                assert "dairy" not in dish["allergens"]
                assert dish["veg_type"] in ("veg", "jain")
                assert "soup" not in dish["name"].lower()
                assert "soup" not in dish["concept_id"].lower()

            # Second request reuses weather_cache (calls["n"] stays 1)
            s2 = await client.get("/api/suggestions", headers=hdr)
            assert s2.status_code == 200
            assert calls["n"] == 1

            # 2. Opt-out persistence skips weather without errors
            ropt = await client.post("/api/suggestions/opt-out", headers=hdr, json={"opt_out": True})
            assert ropt.status_code == 200
            assert ropt.json()["suggestions_opt_out"] is True
            s3 = await client.get("/api/suggestions", headers=hdr)
            assert s3.status_code == 200
            assert s3.json()["weather_opted_out"] is True
            assert s3.json()["weather"] is None
            assert "opted out" in (s3.json()["weather_unavailable_reason"] or "").lower()

            # Turn opt-out back off and simulate weather provider outage on fresh city Pune
            r_on = await client.post("/api/suggestions/opt-out", headers=hdr, json={"opt_out": False})
            assert r_on.status_code == 200
            r_city = await client.patch("/api/me", headers=hdr, json={"city": "Pune"})
            assert r_city.status_code == 200, r_city.text

            async def _mock_timeout(self, url, *args, **kwargs):
                if "api.open-meteo.com" in str(url):
                    raise httpx.TimeoutException("Open-Meteo timeout")
                return await orig_get(self, url, *args, **kwargs)

            monkeypatch.setattr(httpx.AsyncClient, "get", _mock_timeout)
            s4 = await client.get("/api/suggestions", headers=hdr)
            assert s4.status_code == 200
            d4 = s4.json()
            assert d4["weather"] is None
            assert d4["weather_unavailable_reason"]
            assert d4["suggestions"], "Time-only fallback should still provide safe dishes"

    _run_async(_scenario())
