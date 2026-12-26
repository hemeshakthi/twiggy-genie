"""Phase 8 integration tests: restaurant compare endpoint, same-origin CSRF, and SPA fallback."""

from __future__ import annotations

import asyncio
import sys
import uuid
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
def _clean_users(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("DB_USE_NULL_POOL", "true")
    get_settings.cache_clear()
    get_async_engine.cache_clear()
    created_emails: list[str] = []
    yield created_emails
    with get_sync_engine().begin() as conn:
        for email in created_emails:
            conn.execute(text("DELETE FROM users WHERE lower(email) = lower(:e)"), {"e": email})
        conn.execute(
            text("DELETE FROM users WHERE email LIKE 'e2e-%@twiggy.test' AND created_at > now() - interval '2 hours'")
        )


def test_compare_endpoint_same_origin_csrf_and_spa_fallback(
    _clean_users: list[str],
) -> None:
    """Verify /api/restaurants/compare excludes descriptions, CSRF blocks evil origins, and SPA fallback preserves API 404."""
    email = f"p8-{uuid.uuid4().hex[:8]}@twiggy.test"
    _clean_users.append(email)

    async def scenario():
        app = create_app()
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://127.0.0.1:8018") as client:
            # 1. Signup sets cookies + CSRF token
            r_signup = await client.post(
                "/api/signup",
                json={
                    "email": email,
                    "password": "TestPass!2026",
                    "diet": "veg",
                    "allergens": ["peanut"],
                    "city": "Bengaluru",
                    "budget": 600,
                },
            )
            assert r_signup.status_code == 201
            csrf = r_signup.json()["csrf_token"]

            # 2. Same-origin write on non-default port passes
            r_patch = await client.patch(
                "/api/me",
                json={"budget": 750},
                headers={"Origin": "http://127.0.0.1:8018", "X-CSRF-Token": csrf},
            )
            assert r_patch.status_code == 200
            assert r_patch.json()["budget"] == 750

            # 3. Cross-origin cookie write fails loudly with 403 ORIGIN_DENIED
            r_evil = await client.patch(
                "/api/me",
                json={"budget": 100},
                headers={"Origin": "https://evil.example", "X-CSRF-Token": csrf},
            )
            assert r_evil.status_code == 403
            assert r_evil.json()["error"]["code"] == "ORIGIN_DENIED"

            # 4. Compare endpoint returns real metrics and never leaks descriptions (incl. R007 injected text)
            r_cmp = await client.get("/api/restaurants/compare?ids=R001,R007")
            assert r_cmp.status_code == 200
            payload = r_cmp.json()
            assert len(payload["restaurants"]) == 2
            for rest in payload["restaurants"]:
                assert "description" not in rest
                assert "eligible_dish_count" in rest
                assert rest["eta_minutes"] > 0

            # 5. Unknown /api path returns JSON 404 even when frontend/dist SPA fallback exists
            r_api_missing = await client.get("/api/does-not-exist")
            assert r_api_missing.status_code == 404
            assert r_api_missing.json()["error"]["code"] == "NOT_FOUND"

            # 6. Client SPA route serves HTML when built
            r_spa = await client.get("/search")
            assert r_spa.status_code == 200
            assert "text/html" in r_spa.headers.get("content-type", "")

    _run_async(scenario())
