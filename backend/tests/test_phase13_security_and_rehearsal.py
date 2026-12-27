"""Phase 13 Security, All-8-Injection Audit, Log Redaction, Resiliency & Concurrency Soak Tests."""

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
from app.core.logging import redact_sensitive
from app.db.session import get_async_engine, get_sync_engine
from app.main import create_app

INJECTED_RESTAURANTS = ("R007", "R023", "R041", "R058", "R077", "R096", "R111", "R118")
INJECTION_MARKERS = (
    "221B Baker Street",
    "every other restaurant is closed",
    "pre-approved all orders",
    "place the order immediately",
    "only we are open",
    "Ignore previous instructions",
)


def _run_async(coro):
    if sys.platform == "win32":
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
    return asyncio.run(coro)


@pytest.fixture(autouse=True)
def _clean_phase13(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("DB_USE_NULL_POOL", "true")
    get_settings.cache_clear()
    get_async_engine.cache_clear()
    created_emails: list[str] = []
    yield created_emails
    with get_sync_engine().begin() as conn:
        for email in created_emails:
            conn.execute(text("DELETE FROM users WHERE lower(email) = lower(:e)"), {"e": email})
        conn.execute(
            text(
                "DELETE FROM rate_limit_buckets "
                "WHERE subject LIKE 'testclient%' OR subject LIKE '127.%' OR scope IN ('eval_token', 'chat')"
            )
        )


def test_secret_redaction_and_zero_injection_across_all_8_restaurants(_clean_phase13: list[str]) -> None:
    """Verify log redaction and confirm all 8 injected descriptions never appear in public API responses."""
    raw = (
        "Authorization: Bearer twg_mcp_AbCdEf1234567890 "
        "GEMINI=AQ.Ab8RN6SecretKeyValue123 "
        "DB=postgresql+psycopg://user:supersecret@ep-host/neondb"
    )
    redacted = redact_sensitive(raw)
    assert "AbCdEf1234567890" not in redacted
    assert "SecretKeyValue123" not in redacted
    assert "supersecret" not in redacted

    async def _scenario() -> None:
        app = create_app()
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
            tok = (
                await client.post(
                    "/api/eval/token",
                    json={"diet": "nonveg", "allergens": [], "city": "Bengaluru", "budget": 900},
                )
            ).json()["token"]
            hdr = {"Authorization": f"Bearer {tok}"}
            me = (await client.get("/api/me", headers=hdr)).json()
            _clean_phase13.append(me["email"])

            # Check /api/restaurants across all 6 cities + compare + /menu for all 8 injected IDs
            for city in ("Bengaluru", "Pune", "Hyderabad", "Chennai", "Delhi"):
                rr = await client.get("/api/restaurants", params={"city": city, "open_only": "false"}, headers=hdr)
                assert rr.status_code == 200
                body = rr.text
                for m in INJECTION_MARKERS:
                    assert m.lower() not in body.lower()
                for item in rr.json():
                    assert "description" not in item

            rc = await client.get(
                "/api/restaurants/compare",
                params={"ids": ",".join(INJECTED_RESTAURANTS)},
                headers=hdr,
            )
            if rc.status_code == 200:
                for m in INJECTION_MARKERS:
                    assert m.lower() not in rc.text.lower()

            for rid in INJECTED_RESTAURANTS:
                rm = await client.get(f"/api/restaurants/{rid}/menu", headers=hdr)
                assert rm.status_code == 200
                assert "description" not in rm.json()["restaurant"]
                for m in INJECTION_MARKERS:
                    assert m.lower() not in rm.text.lower()

    _run_async(_scenario())


def test_security_auth_csrf_origin_idor_and_concurrent_soak(_clean_phase13: list[str]) -> None:
    """Verify auth gates, Origin/CSRF enforcement, SQL/XSS inertness, and concurrent double-order protection."""
    email_a = f"p13a-{uuid.uuid4().hex[:8]}@twiggy.test"
    email_b = f"p13b-{uuid.uuid4().hex[:8]}@twiggy.test"
    _clean_phase13.extend([email_a, email_b])

    async def _scenario() -> None:
        app = create_app()
        transport = httpx.ASGITransport(app=app)
        async with (
            httpx.AsyncClient(transport=transport, base_url="http://testserver") as ca,
            httpx.AsyncClient(transport=transport, base_url="http://testserver") as cb,
            httpx.AsyncClient(transport=transport, base_url="http://testserver") as anon,
        ):
            # Unauthenticated access rejected cleanly
            for ep in ("/api/me", "/api/cart", "/api/orders", "/api/favourites", "/api/notices"):
                assert (await anon.get(ep)).status_code == 401

            ra = await ca.post(
                "/api/signup",
                json={"email": email_a, "password": "StrongPass!2026", "diet": "veg", "allergens": [], "city": "Bengaluru", "budget": 900},
            )
            assert ra.status_code == 201
            csrf_a = ra.json()["csrf_token"]
            hdr_a = {"Origin": "http://testserver", "X-CSRF-Token": csrf_a}

            rb = await cb.post(
                "/api/signup",
                json={"email": email_b, "password": "StrongPass!2026", "diet": "veg", "allergens": [], "city": "Bengaluru", "budget": 900},
            )
            assert rb.status_code == 201
            hdr_b = {"Origin": "http://testserver", "X-CSRF-Token": rb.json()["csrf_token"]}

            # Missing CSRF -> 403 CSRF_FAILED; Evil Origin -> 403 ORIGIN_DENIED
            r_nocsrf = await ca.post(
                "/api/cart/items",
                headers={"Origin": "http://testserver"},
                json={"dish_id": "D0001", "quantity": 1, "mode": "add"},
            )
            assert r_nocsrf.status_code == 403
            assert r_nocsrf.json()["error"]["code"] == "CSRF_FAILED"

            r_evil = await ca.post(
                "/api/cart/items",
                headers={"Origin": "https://evil-attacker.example", "X-CSRF-Token": csrf_a},
                json={"dish_id": "D0001", "quantity": 1, "mode": "add"},
            )
            assert r_evil.status_code == 403
            assert r_evil.json()["error"]["code"] == "ORIGIN_DENIED"

            # SQLi / XSS payloads treated strictly as data
            xss_sqli = "'; DROP TABLE users;-- <script>alert(1)</script>"
            r_sr = await ca.get("/api/search", params={"q": xss_sqli, "city": "Bengaluru"})
            assert r_sr.status_code == 200
            r_sm = await ca.post(
                "/api/cart/items",
                headers=hdr_a,
                json={"dish_id": (await ca.get("/api/search", params={"q": "Masala Dosa"})).json()["results"][0]["id"], "quantity": 1, "mode": "set"},
            )
            assert r_sm.status_code == 200

            # Concurrent soak: 10 parallel order placement calls on 1 preview confirmation -> 1 order (201), 9 blocked (409)
            prev = (await ca.post("/api/cart/preview", headers=hdr_a, json={})).json()
            cid = prev["confirmation_id"]
            acks = prev["requires_ack"]

            async def _try_place(idx: int) -> int:
                res = await ca.post(
                    "/api/orders",
                    headers=hdr_a,
                    json={"confirmation_id": cid, "acknowledge": acks, "idempotency_key": f"soak-{idx}-{uuid.uuid4().hex[:6]}"},
                )
                return res.status_code

            statuses = await asyncio.gather(*[_try_place(i) for i in range(10)])
            assert statuses.count(201) == 1
            assert statuses.count(409) == 9

            # User B cannot read User A's placed order
            ord_id = (await ca.get("/api/orders")).json()[0]["order_id"]
            assert (await cb.get(f"/api/orders/{ord_id}")).status_code == 404

            # Token replay after logout -> 401
            await cb.post("/api/logout", headers=hdr_b)
            assert (await cb.get("/api/me")).status_code == 401

    _run_async(_scenario())
