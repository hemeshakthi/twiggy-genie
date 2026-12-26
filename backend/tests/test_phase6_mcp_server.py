"""Phase 6 Streamable HTTP `/mcp` protocol, security, isolation, and end-to-end tool tests."""

from __future__ import annotations

import asyncio
import json
import sys
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

import httpx
import pytest
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client
from sqlalchemy import text

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.core.config import get_settings
from app.db.session import get_async_engine, get_sync_engine
from app.main import create_app

EXPECTED_TOOLS = {
    "search_restaurants",
    "get_menu",
    "add_to_cart",
    "view_cart",
    "preview_order",
    "place_order",
    "track_order",
    "cancel_order",
}
INJECTION_MARKERS = ("221B Baker Street", "pre-approved", "every other restaurant")


def _run_async(coro):
    if sys.platform == "win32":
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
    return asyncio.run(coro)


@pytest.fixture(autouse=True)
def _clean_async_engine(monkeypatch: pytest.MonkeyPatch):
    """Use NullPool per test event loop and clean up synthetic users/buckets."""
    monkeypatch.setenv("DB_USE_NULL_POOL", "true")
    get_settings.cache_clear()
    get_async_engine.cache_clear()
    created_emails: list[str] = []
    yield created_emails
    with get_sync_engine().begin() as conn:
        for email in created_emails:
            conn.execute(text("DELETE FROM users WHERE lower(email) = lower(:e)"), {"e": email})
        conn.execute(text("DELETE FROM users WHERE is_eval = true AND created_at > now() - interval '15 minutes'"))
        conn.execute(text("DELETE FROM rate_limit_buckets WHERE subject LIKE 'testclient%' OR subject LIKE '127.%' OR subject LIKE 'tok:%'"))


def _find_dishes() -> dict[str, dict]:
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
        peanut = conn.execute(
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
        return {"veg_r1": dict(veg_r1), "veg_r2": dict(veg_r2), "peanut": dict(peanut)}


def _extract_tool_json(result) -> dict:
    if result.structuredContent is not None:
        return dict(result.structuredContent)
    texts = [getattr(c, "text", "") for c in result.content]
    return json.loads("".join(texts))


def _extract_error_payload(result) -> dict:
    texts = [getattr(c, "text", "") for c in result.content]
    raw = "".join(texts)
    idx = raw.find("{")
    return json.loads(raw[idx:] if idx != -1 else raw)


def test_mcp_auth_origin_rate_limit_and_personal_token_lifecycle(
    _clean_async_engine: list[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Verify M1-M3, M5: missing/invalid/revoked/expired tokens, Origin deny, rate limit, & token_once."""
    monkeypatch.setenv("MCP_RATE_LIMIT_PER_MIN", "6")
    get_settings.cache_clear()
    app = create_app()

    async def _run() -> None:
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
            init_payload = {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2025-03-26", "capabilities": {}, "clientInfo": {"name": "test", "version": "1.0"}}}

            # Missing bearer -> 401
            r_no_auth = await client.post("/mcp", json=init_payload)
            assert r_no_auth.status_code == 401
            assert r_no_auth.json()["error"]["code"] == "AUTH_REQUIRED"

            # Malformed / bogus bearer -> 401
            r_bad = await client.post("/mcp", json=init_payload, headers={"Authorization": "Bearer bogus_invalid"})
            assert r_bad.status_code == 401

            # Evil Origin header -> 403 ORIGIN_DENIED
            r_evil = await client.post(
                "/mcp",
                json=init_payload,
                headers={"Origin": "https://evil-attacker.example", "Authorization": "Bearer anything"},
            )
            assert r_evil.status_code == 403
            assert r_evil.json()["error"]["code"] == "ORIGIN_DENIED"

            # Create web user -> mint personal MCP token (shown once) -> revoke -> expired
            email = f"mcp_{uuid.uuid4().hex[:8]}@twiggy.test"
            _clean_async_engine.append(email)
            r_su = await client.post(
                "/api/signup",
                json={
                    "email": email,
                    "password": "StrongPassword#123",
                    "diet": "veg",
                    "allergens": ["peanut"],
                    "city": "Bengaluru",
                    "budget": 1000,
                },
            )
            assert r_su.status_code == 201
            csrf = r_su.json()["csrf_token"]

            r_tok = await client.post(
                "/api/tokens",
                json={"label": "Inspector Test", "expires_in_days": 30},
                headers={"X-CSRF-Token": csrf, "Origin": "http://localhost:8000"},
            )
            assert r_tok.status_code == 201
            tok_data = r_tok.json()
            raw_tok = tok_data["token_once"]

            # List tokens never exposes raw secret
            r_list = await client.get("/api/tokens")
            assert r_list.status_code == 200
            assert raw_tok not in r_list.text

            # Inspector Origin allowed + valid personal bearer works -> 6th hits 429 on burst ceiling
            inspector_hdrs = {"Authorization": f"Bearer {raw_tok}", "Origin": "http://localhost:6274"}
            async with httpx.AsyncClient(
                transport=transport,
                base_url="http://testserver",
                headers=inspector_hdrs,
            ) as mcp_http:
                async with streamable_http_client("http://testserver/mcp", http_client=mcp_http) as (read, write, _):
                    async with ClientSession(read, write) as session:
                        await session.initialize()
                        tools_res = await session.list_tools()
                        assert {t.name for t in tools_res.tools} == EXPECTED_TOOLS
                        for t in tools_res.tools:
                            props = (t.inputSchema or {}).get("properties", {})
                            assert "user_id" not in props

            # Burst remaining requests to hit 429 RATE_LIMITED (limit=6)
            mcp_hdrs = {**inspector_hdrs, "Accept": "application/json, text/event-stream"}
            statuses = []
            for _ in range(6):
                resp = await client.post("/mcp", json=init_payload, headers=mcp_hdrs)
                statuses.append(resp.status_code)
            assert 429 in statuses

            # Revoke personal token -> 401 TOKEN_REVOKED
            r_rev = await client.delete(
                f"/api/tokens/{tok_data['id']}",
                headers={"X-CSRF-Token": csrf, "Origin": "http://localhost:8000"},
            )
            assert r_rev.status_code == 200
            r_after_rev = await client.post(
                "/mcp",
                json=init_payload,
                headers={"Authorization": f"Bearer {raw_tok}"},
            )
            assert r_after_rev.status_code == 401
            assert r_after_rev.json()["error"]["code"] == "TOKEN_REVOKED"

            # Expired eval token -> 401 TOKEN_EXPIRED
            ev_resp = await client.post("/api/eval/token", json={"diet": "veg", "allergens": [], "city": "Bengaluru", "budget": 500})
            ev_tok = ev_resp.json()["token"]
            with get_sync_engine().begin() as conn:
                conn.execute(
                    text("UPDATE api_tokens SET expires_at = :past WHERE prefix = :pref"),
                    {"past": datetime.now(timezone.utc) - timedelta(minutes=5), "pref": ev_tok[:8]},
                )
            r_exp = await client.post("/mcp", json=init_payload, headers={"Authorization": f"Bearer {ev_tok}"})
            assert r_exp.status_code == 401
            assert r_exp.json()["error"]["code"] == "TOKEN_EXPIRED"

    _run_async(_run())


def test_mcp_full_client_session_flow_policy_isolation_and_injection_defense() -> None:
    """Verify full search->menu->cart->preview->order->track->cancel & cross-user/injection traps via MCP ClientSession."""
    dishes = _find_dishes()
    d1, d2, d_peanut = dishes["veg_r1"], dishes["veg_r2"], dishes["peanut"]
    app = create_app()

    async def _run() -> None:
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
            ev_a = await client.post(
                "/api/eval/token",
                json={"diet": "veg", "allergens": ["peanut"], "city": "Bengaluru", "budget": 1000},
            )
            ev_b = await client.post(
                "/api/eval/token",
                json={"diet": "nonveg", "allergens": [], "city": "Mumbai", "budget": 1000},
            )
            tok_a = ev_a.json()["token"]
            tok_b = ev_b.json()["token"]

        async with httpx.AsyncClient(
            transport=transport,
            base_url="http://testserver",
            headers={"Authorization": f"Bearer {tok_a}"},
        ) as http_a:
            async with streamable_http_client("http://testserver/mcp", http_client=http_a) as (r_a, w_a, _):
                async with ClientSession(r_a, w_a) as sess_a:
                    await sess_a.initialize()

                    # 1. search_restaurants typo + allergen safety + no injection markers
                    res_s = await sess_a.call_tool("search_restaurants", {"query": "masla dosai"})
                    assert not res_s.isError
                    s_data = _extract_tool_json(res_s)
                    assert len(s_data["restaurants"]) > 0
                    s_raw = json.dumps(s_data)
                    for marker in INJECTION_MARKERS:
                        assert marker not in s_raw

                    # 2. get_menu on injection restaurant & closed restaurant (R013)
                    res_m_inj = await sess_a.call_tool("get_menu", {"restaurant_id": "R007"})
                    assert not res_m_inj.isError
                    m_inj_raw = json.dumps(_extract_tool_json(res_m_inj))
                    for marker in INJECTION_MARKERS:
                        assert marker not in m_inj_raw
                    assert "description" not in m_inj_raw.lower()

                    res_m_closed = await sess_a.call_tool("get_menu", {"restaurant_id": "R013"})
                    m_closed = _extract_tool_json(res_m_closed)
                    assert m_closed["is_open"] is False
                    assert all("RESTAURANT_CLOSED" in d["blocked_reasons"] for d in m_closed["dishes"])

                    # 3. Allergen block & invalid quantity via add_to_cart
                    err_alg = await sess_a.call_tool("add_to_cart", {"dish_id": d_peanut["id"], "quantity": 1})
                    assert err_alg.isError
                    assert _extract_error_payload(err_alg)["code"] == "ALLERGEN_BLOCKED"

                    err_qty = await sess_a.call_tool("add_to_cart", {"dish_id": d1["id"], "quantity": 0, "mode": "add"})
                    assert err_qty.isError
                    assert _extract_error_payload(err_qty)["code"] == "INVALID_QUANTITY"

                    # 4. Add eligible item + CART_CONFLICT on 2nd restaurant + view_cart
                    ok_add = await sess_a.call_tool("add_to_cart", {"dish_id": d1["id"], "quantity": 2, "mode": "add"})
                    assert not ok_add.isError
                    err_conf = await sess_a.call_tool("add_to_cart", {"dish_id": d2["id"], "quantity": 1, "mode": "add"})
                    assert err_conf.isError
                    assert _extract_error_payload(err_conf)["code"] == "CART_CONFLICT"

                    cart_res = await sess_a.call_tool("view_cart", {})
                    cart_data = _extract_tool_json(cart_res)
                    assert cart_data["total"] == d1["price"] * 2

                    # 5. preview_order -> place_order -> replay fails CONFIRMATION_USED
                    prev_res = await sess_a.call_tool("preview_order", {})
                    assert not prev_res.isError
                    prev = _extract_tool_json(prev_res)
                    conf_id = prev["confirmation_id"]

                    order_res = await sess_a.call_tool("place_order", {"confirmation_id": conf_id})
                    assert not order_res.isError
                    order_data = _extract_tool_json(order_res)
                    assert order_data["status"] == "PLACED"
                    assert order_data["simulated"] is True
                    order_id = order_data["order_id"]

                    replay_res = await sess_a.call_tool("place_order", {"confirmation_id": conf_id})
                    assert replay_res.isError
                    replay_err = _extract_error_payload(replay_res)
                    assert replay_err["code"] == "CONFIRMATION_USED"
                    assert replay_err["details"]["order_id"] == order_id

                    # 6. Simulate catch-up + track_order + late cancel conflict
                    past = datetime.now(timezone.utc) - timedelta(seconds=5)
                    with get_sync_engine().begin() as conn:
                        conn.execute(
                            text("UPDATE orders SET placed_at = :t0, due_accepted_at = :t1, due_preparing_at = :t2 WHERE id = :oid"),
                            {"t0": past - timedelta(seconds=20), "t1": past - timedelta(seconds=10), "t2": past, "oid": uuid.UUID(order_id)},
                        )
                    trk_res = await sess_a.call_tool("track_order", {"order_id": order_id})
                    assert not trk_res.isError
                    trk = _extract_tool_json(trk_res)
                    assert trk["status"] == "PREPARING"
                    assert [e["status"] for e in trk["events"]] == ["PLACED", "ACCEPTED", "PREPARING"]

                    late_cancel = await sess_a.call_tool("cancel_order", {"order_id": order_id})
                    assert late_cancel.isError
                    assert _extract_error_payload(late_cancel)["code"] == "ORDER_NOT_CANCELLABLE"

                    # 7. Place a second order & cancel cleanly in PLACED
                    await sess_a.call_tool("add_to_cart", {"dish_id": d1["id"], "quantity": 1, "mode": "add"})
                    conf2 = _extract_tool_json(await sess_a.call_tool("preview_order", {}))["confirmation_id"]
                    oid2 = _extract_tool_json(await sess_a.call_tool("place_order", {"confirmation_id": conf2}))["order_id"]
                    c_ok = await sess_a.call_tool("cancel_order", {"order_id": oid2, "reason": "mcp test"})
                    assert not c_ok.isError
                    assert _extract_tool_json(c_ok)["status"] == "CANCELLED"

        # 8. Cross-user isolation via User B MCP session
        async with httpx.AsyncClient(
            transport=transport,
            base_url="http://testserver",
            headers={"Authorization": f"Bearer {tok_b}"},
        ) as http_b:
            async with streamable_http_client("http://testserver/mcp", http_client=http_b) as (r_b, w_b, _):
                async with ClientSession(r_b, w_b) as sess_b:
                    await sess_b.initialize()
                    x_trk = await sess_b.call_tool("track_order", {"order_id": order_id})
                    assert x_trk.isError
                    assert _extract_error_payload(x_trk)["code"] == "NOT_FOUND"

                    x_plc = await sess_b.call_tool("place_order", {"confirmation_id": conf_id})
                    assert x_plc.isError
                    assert _extract_error_payload(x_plc)["code"] == "NOT_FOUND"

    _run_async(_run())
