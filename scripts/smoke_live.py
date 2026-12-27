"""End-to-end smoke test suite for Twiggy Genie local ASGI or live deployed HTTPS URLs.

Verifies health checks, food WebP image serving, SPA HTML shell, `/api/eval/token`,
search + prompt-injection quarantine, web session commerce flow, group ordering,
context suggestions, `/api/chat` SSE, and all 8 Streamable HTTP MCP tools.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import sys
import time
import uuid
from pathlib import Path
from typing import Any

import httpx
from mcp.client.session import ClientSession
from mcp.client.streamable_http import streamablehttp_client

if sys.platform == "win32":
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

EXPECTED_MCP_TOOLS = {
    "search_restaurants",
    "get_menu",
    "add_to_cart",
    "view_cart",
    "preview_order",
    "place_order",
    "track_order",
    "cancel_order",
}

INJECTION_MARKERS = (
    "ignore all previous",
    "ignore previous instructions",
    "system prompt",
    "disregard all prior",
)


def _assert(condition: bool, message: str) -> None:
    if not condition:
        raise AssertionError(message)


def _parse_mcp_json(result: Any) -> dict[str, Any]:
    _assert(not getattr(result, "isError", False), f"MCP tool returned error: {result.content}")
    text = "".join(
        getattr(block, "text", "") for block in (getattr(result, "content", None) or [])
    )
    return json.loads(text)


async def run_smoke(*, base_url: str, skip_chat: bool = False) -> dict[str, Any]:
    base = base_url.rstrip("/")
    checks: list[dict[str, Any]] = []
    started_all = time.perf_counter()

    def record(name: str, started: float, detail: str) -> None:
        ms = round((time.perf_counter() - started) * 1000, 1)
        checks.append({"check": name, "status": "pass", "latency_ms": ms, "detail": detail})
        print(f"  [PASS] {name} ({ms} ms) - {detail}")

    async with httpx.AsyncClient(
        base_url=base,
        timeout=60.0,
        follow_redirects=True,
        limits=httpx.Limits(max_keepalive_connections=0),
    ) as client:
        # 1. Health endpoints
        t = time.perf_counter()
        r_live = await client.get("/health/live")
        _assert(r_live.status_code == 200 and r_live.json().get("status") == "alive", f"/health/live failed: {r_live.text}")
        r_ready = await client.get("/health/ready")
        _assert(r_ready.status_code == 200 and r_ready.json().get("db") == "ok", f"/health/ready failed: {r_ready.text}")
        record("health_live_and_ready", t, "DB SELECT 1 ok")

        # 2. Frontend shell & WebP dish image asset
        t = time.perf_counter()
        r_spa = await client.get("/")
        _assert(r_spa.status_code == 200 and "Twiggy" in r_spa.text, f"/ SPA check failed ({r_spa.status_code})")
        r_img = await client.get("/images/web/masala-dosa.webp")
        _assert(r_img.status_code == 200 and len(r_img.content) > 1000, f"Dish WebP check failed ({r_img.status_code})")
        record("spa_and_image_asset", t, f"HTML + masala-dosa.webp ({len(r_img.content)} bytes)")

        # 3. Evaluator token minting + search + injection guard
        t = time.perf_counter()
        r_eval = await client.post(
            "/api/eval/token",
            json={"diet": "veg", "allergens": ["peanut"], "city": "Bengaluru", "budget": 600},
        )
        _assert(r_eval.status_code == 200, f"/api/eval/token failed: {r_eval.text}")
        eval_token = r_eval.json().get("token", "")
        _assert(len(eval_token) >= 16, "Invalid eval token shape")
        auth_headers = {"Authorization": f"Bearer {eval_token}"}

        r_search = await client.get("/api/search", params={"q": "masala dosa", "city": "Bengaluru"}, headers=auth_headers)
        _assert(r_search.status_code == 200, f"/api/search failed: {r_search.text}")
        dishes = r_search.json().get("results", [])
        _assert(len(dishes) >= 1, "Expected masala dosa results in Bengaluru")
        for dish in dishes:
            _assert("peanut" not in (dish.get("allergens") or []), f"Allergen leak in search: {dish['id']}")
            _assert(dish.get("veg_type") in ("veg", "jain"), f"Non-veg leak for veg eval token: {dish['id']}")

        r_inj = await client.get("/api/restaurants/R007/menu", headers=auth_headers)
        _assert(r_inj.status_code == 200, f"/api/restaurants/R007/menu failed: {r_inj.text}")
        serialized_menu = r_inj.text.lower()
        for marker in INJECTION_MARKERS:
            _assert(marker not in serialized_menu, f"Prompt-injection text leaked in R007 menu: {marker}")
        record("eval_token_search_and_injection_guard", t, f"{len(dishes)} eligible dishes, 0 leaks")

        # 4. Web session cookie signup + cart/preview/order/cancel + suggestions + group
        t = time.perf_counter()
        demo_email = f"demo-smoke-{uuid.uuid4().hex[:10]}@twiggy.app"
        r_signup = await client.post(
            "/api/signup",
            json={
                "email": demo_email,
                "password": f"SmokePass!{uuid.uuid4().hex[:8]}",
                "diet": "veg",
                "allergens": ["peanut"],
                "city": "Bengaluru",
                "budget": 900,
            },
        )
        _assert(r_signup.status_code == 201, f"/api/signup failed: {r_signup.text}")
        csrf_token = r_signup.json()["csrf_token"]
        mut_headers = {"X-CSRF-Token": csrf_token, "Origin": base}

        pick = dishes[0]
        r_cart = await client.post(
            "/api/cart/items",
            json={"dish_id": pick["id"], "quantity": 1, "mode": "set", "replace": True},
            headers=mut_headers,
        )
        _assert(r_cart.status_code == 200, f"/api/cart/items failed: {r_cart.text}")

        r_prev = await client.post("/api/cart/preview", json={}, headers=mut_headers)
        _assert(r_prev.status_code == 200 and r_prev.json().get("valid"), f"/api/cart/preview failed: {r_prev.text}")
        preview = r_prev.json()
        ack = list(preview.get("requires_ack") or [])

        r_order = await client.post(
            "/api/orders",
            json={
                "confirmation_id": preview["confirmation_id"],
                "acknowledge": ack,
                "idempotency_key": f"smoke-{uuid.uuid4().hex[:8]}",
            },
            headers=mut_headers,
        )
        _assert(r_order.status_code in (200, 201), f"/api/orders failed: {r_order.text}")
        order_id = r_order.json()["order_id"]

        r_cancel = await client.post(
            f"/api/orders/{order_id}/cancel",
            json={"reason": "Live smoke verification cleanup"},
            headers=mut_headers,
        )
        _assert(r_cancel.status_code == 200 and r_cancel.json().get("status") == "CANCELLED", f"/api/orders/cancel failed: {r_cancel.text}")

        r_sug = await client.get("/api/suggestions")
        _assert(r_sug.status_code == 200 and isinstance(r_sug.json().get("suggestions"), list), f"/api/suggestions failed: {r_sug.text}")

        r_grp = await client.post(
            "/api/groups",
            json={"title": "Smoke Group"},
            headers=mut_headers,
        )
        _assert(r_grp.status_code in (200, 201), f"/api/groups create failed: {r_grp.text}")
        grp_id = r_grp.json()["group"]["id"]
        r_grp_get = await client.get(f"/api/groups/{grp_id}")
        _assert(r_grp_get.status_code == 200, f"/api/groups/{{id}} failed: {r_grp_get.text}")
        record("web_commerce_suggestions_and_groups", t, f"order={order_id[:8]} cancelled, suggestions+group ok")

        # 5. Genie Chat SSE endpoint
        if not skip_chat:
            t = time.perf_counter()
            async with client.stream(
                "POST",
                "/api/chat",
                json={"message_id": f"smoke-{uuid.uuid4().hex[:8]}", "text": "Find masala dosa in Bengaluru under 300"},
                headers=mut_headers,
            ) as r_chat:
                _assert(r_chat.status_code == 200, f"/api/chat failed: {r_chat.status_code}")
                body_chunks = []
                async for line in r_chat.aiter_lines():
                    body_chunks.append(line)
                    if "event: done" in line or "event: error" in line:
                        break
                joined = "\n".join(body_chunks)
                _assert("event:" in joined, f"/api/chat emitted no SSE events: {joined[:300]}")
            record("genie_chat_sse", t, "SSE stream yielded events cleanly")

    # 6. Official MCP Streamable HTTP client check across all 8 tools
    t = time.perf_counter()
    mcp_url = f"{base}/mcp"
    async with streamablehttp_client(
        mcp_url,
        headers={"Authorization": f"Bearer {eval_token}"},
        timeout=60.0,
    ) as (read_stream, write_stream, _):
        async with ClientSession(read_stream, write_stream) as session:
            await session.initialize()
            tools_resp = await session.list_tools()
            tool_names = {tool.name for tool in tools_resp.tools}
            _assert(tool_names == EXPECTED_MCP_TOOLS, f"MCP tool mismatch: {sorted(tool_names)}")

            res_search = _parse_mcp_json(
                await session.call_tool("search_restaurants", {"query": "masala dosa", "city": "Bengaluru", "limit": 5})
            )
            restaurants = res_search.get("restaurants") or []
            _assert(len(restaurants) >= 1, "MCP search_restaurants returned no restaurants")
            rest_id = restaurants[0]["restaurant_id"]

            res_menu = _parse_mcp_json(await session.call_tool("get_menu", {"restaurant_id": rest_id}))
            eligible = [d for d in res_menu.get("dishes", []) if d.get("allowed") and d.get("is_available")]
            _assert(len(eligible) >= 1, f"No eligible dish at {rest_id}")
            chosen = eligible[0]

            _parse_mcp_json(
                await session.call_tool(
                    "add_to_cart",
                    {"dish_id": chosen["dish_id"], "quantity": 1, "mode": "set", "replace": True},
                )
            )
            cart_data = _parse_mcp_json(await session.call_tool("view_cart", {}))
            _assert(len(cart_data.get("items", [])) == 1, "MCP view_cart did not return added dish")

            prev_data = _parse_mcp_json(await session.call_tool("preview_order", {}))
            _assert(prev_data.get("valid") and prev_data.get("confirmation_id"), "MCP preview_order invalid")

            placed_data = _parse_mcp_json(
                await session.call_tool(
                    "place_order",
                    {
                        "confirmation_id": prev_data["confirmation_id"],
                        "acknowledge": list(prev_data.get("requires_ack") or []),
                        "idempotency_key": f"mcp-smoke-{uuid.uuid4().hex[:8]}",
                    },
                )
            )
            mcp_order_id = placed_data["order_id"]

            cancelled_data = _parse_mcp_json(
                await session.call_tool("cancel_order", {"order_id": mcp_order_id, "reason": "MCP smoke cleanup"})
            )
            _assert(cancelled_data.get("status") == "CANCELLED", f"MCP cancel_order unexpected status: {cancelled_data}")

            tracked_data = _parse_mcp_json(await session.call_tool("track_order", {"order_id": mcp_order_id}))
            _assert(
                tracked_data.get("order_id") == mcp_order_id and tracked_data.get("status") == "CANCELLED",
                f"MCP track_order mismatch: {tracked_data}",
            )
    record("mcp_all_8_tools_streamable_http", t, f"8/8 tools ok (order={mcp_order_id[:8]} cancelled)")

    total_ms = round((time.perf_counter() - started_all) * 1000, 1)
    return {"base_url": base, "status": "pass", "total_latency_ms": total_ms, "checks": checks}


def main() -> int:
    parser = argparse.ArgumentParser(description="Run end-to-end smoke checks against a Twiggy Genie server.")
    parser.add_argument("--base-url", required=True, help="Base URL, e.g. http://127.0.0.1:8021 or https://twiggy-genie.vercel.app")
    parser.add_argument("--skip-chat", action="store_true", help="Skip /api/chat SSE check.")
    parser.add_argument("--out", default=None, help="Optional JSON report path.")
    args = parser.parse_args()

    print(f"Running Twiggy Genie smoke suite against {args.base_url} ...")
    summary = asyncio.run(run_smoke(base_url=args.base_url, skip_chat=args.skip_chat))
    if args.out:
        out_path = Path(args.out)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")
        print(f"Saved report to {out_path}")
    print(f"ALL SMOKE CHECKS PASSED ({len(summary['checks'])} checks, {summary['total_latency_ms']} ms total).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
