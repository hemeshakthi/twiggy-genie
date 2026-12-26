"""Phase 3 integration and policy tests against live Neon PostgreSQL."""

from __future__ import annotations

import asyncio
import json
import shutil
import sys
import uuid
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import httpx
import pytest
from sqlalchemy import text

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.core.config import get_settings
from app.db.session import get_async_engine, get_sync_engine
from app.main import create_app
from app.services.catalogue_service import DatasetValidationError, validate_dataset_dir
from app.services.policy import blocked_reasons, parse_open_hours_ist

IST = ZoneInfo("Asia/Kolkata")
ROOT_DIR = Path(__file__).resolve().parents[2]
INJECTED_RESTAURANTS = ("R007", "R023", "R041", "R058", "R077", "R096", "R111", "R118")
INJECTION_MARKERS = ("221B Baker Street", "pre-approved", "every other restaurant")


def _run_async(coro):
    if sys.platform == "win32":
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
    return asyncio.run(coro)


@pytest.fixture(autouse=True)
def _clean_async_engine(monkeypatch: pytest.MonkeyPatch):
    """Use NullPool per test event loop and clean up synthetic test users afterwards."""
    monkeypatch.setenv("DB_USE_NULL_POOL", "true")
    get_settings.cache_clear()
    get_async_engine.cache_clear()
    created_emails: list[str] = []
    yield created_emails
    # Clean up any synthetic test users/buckets created during this test
    with get_sync_engine().begin() as conn:
        for email in created_emails:
            conn.execute(text("DELETE FROM users WHERE lower(email) = lower(:e)"), {"e": email})
        conn.execute(text("DELETE FROM users WHERE is_eval = true AND created_at > now() - interval '10 minutes'"))
        conn.execute(text("DELETE FROM rate_limit_buckets WHERE subject LIKE 'testclient%' OR subject LIKE '127.%'"))


def test_dataset_seeded_counts_and_bad_copy_fails_loudly(tmp_path: Path) -> None:
    """E1: Seeded Neon DB has 120/3000/46; corrupt copy fails with quarantine report."""
    with get_sync_engine().connect() as conn:
        assert conn.execute(text("SELECT COUNT(*) FROM restaurants")).scalar_one() == 120
        assert conn.execute(text("SELECT COUNT(*) FROM dishes")).scalar_one() == 3000
        assert conn.execute(text("SELECT COUNT(*) FROM food_ontology")).scalar_one() == 46

    bad_dir = tmp_path / "bad_dataset"
    shutil.copytree(ROOT_DIR / "dataset", bad_dir)
    dishes = json.loads((bad_dir / "dishes.json").read_text(encoding="utf-8"))
    dishes[0]["price"] = -10
    dishes[1]["restaurant_id"] = "R999"
    (bad_dir / "dishes.json").write_text(json.dumps(dishes), encoding="utf-8")

    with pytest.raises(DatasetValidationError) as exc_info:
        validate_dataset_dir(bad_dir)
    assert len(exc_info.value.quarantine) >= 2


def test_policy_matrix_and_overnight_hours() -> None:
    """D1-D7, T1, T3: Pure policy matrix and overnight 18:00-02:00 IST hours."""
    # veg blocks nonveg and egg
    assert "DIET_BLOCKED" in blocked_reasons(
        diet="veg", profile_allergens=[], dish_veg_type="nonveg",
        dish_jain_friendly=False, dish_allergens=[], restaurant_is_open=True,
    )
    assert "DIET_BLOCKED" in blocked_reasons(
        diet="veg", profile_allergens=[], dish_veg_type="egg",
        dish_jain_friendly=False, dish_allergens=[], restaurant_is_open=True,
    )
    # eggetarian allows egg, blocks nonveg
    assert blocked_reasons(
        diet="eggetarian", profile_allergens=[], dish_veg_type="egg",
        dish_jain_friendly=False, dish_allergens=[], restaurant_is_open=True,
    ) == []
    assert "DIET_BLOCKED" in blocked_reasons(
        diet="eggetarian", profile_allergens=[], dish_veg_type="nonveg",
        dish_jain_friendly=False, dish_allergens=[], restaurant_is_open=True,
    )
    # jain requires jain_friendly
    assert "DIET_BLOCKED" in blocked_reasons(
        diet="jain", profile_allergens=[], dish_veg_type="veg",
        dish_jain_friendly=False, dish_allergens=[], restaurant_is_open=True,
    )
    assert blocked_reasons(
        diet="jain", profile_allergens=[], dish_veg_type="veg",
        dish_jain_friendly=True, dish_allergens=[], restaurant_is_open=True,
    ) == []
    # multiple allergens and closed flag
    reasons = blocked_reasons(
        diet="nonveg", profile_allergens=["egg", "dairy"], dish_veg_type="egg",
        dish_jain_friendly=False, dish_allergens=["egg", "dairy", "gluten"], restaurant_is_open=False,
    )
    assert reasons == ["RESTAURANT_CLOSED", "ALLERGEN_BLOCKED:dairy", "ALLERGEN_BLOCKED:egg"]

    # T3: overnight 18:00-02:00 IST
    assert parse_open_hours_ist("18:00-02:00", datetime(2026, 12, 26, 17, 59, tzinfo=IST))[0] is False
    assert parse_open_hours_ist("18:00-02:00", datetime(2026, 12, 26, 18, 0, tzinfo=IST))[0] is True
    assert parse_open_hours_ist("18:00-02:00", datetime(2026, 12, 27, 1, 59, tzinfo=IST))[0] is True
    assert parse_open_hours_ist("18:00-02:00", datetime(2026, 12, 27, 2, 0, tzinfo=IST))[0] is False


def test_eval_token_profile_search_f1_f2_s1_t6_b1() -> None:
    """F1, F2, B1, T6, T7, E2, S1, M1 across eval token, search, and menu endpoints."""
    app = create_app()

    async def run() -> None:
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
            # M1: unauthenticated rejected
            assert (await client.get("/api/me")).status_code == 401

            # E2: unsupported city rejected
            bad_city = await client.post(
                "/api/eval/token",
                json={"diet": "veg", "allergens": [], "city": "Kochi", "budget": 500},
            )
            assert bad_city.status_code == 422
            assert bad_city.json()["error"]["code"] == "UNSUPPORTED_CITY"

            # F2: lowercase city normalized to Bengaluru; T7 city-centre estimate
            tok_veg = await client.post(
                "/api/eval/token",
                json={"diet": "veg", "allergens": ["peanut"], "city": "bengaluru", "budget": 500},
            )
            assert tok_veg.status_code == 200
            veg_headers = {"Authorization": f"Bearer {tok_veg.json()['token']}"}

            me = await client.get("/api/me", headers=veg_headers)
            assert me.status_code == 200
            assert me.json()["city"] == "Bengaluru"
            assert me.json()["eta_basis"] == "city-centre estimate"

            # Check R001 menu: D0002 (nonveg) & D0010 (peanut) blocked, D0005 allowed, no description
            menu_r1 = await client.get("/api/restaurants/R001/menu", headers=veg_headers)
            assert menu_r1.status_code == 200
            menu_json = menu_r1.json()
            assert "description" not in menu_json["restaurant"]
            by_id = {d["id"]: d for d in menu_json["dishes"]}
            assert by_id["D0005"]["allowed"] is True
            assert "DIET_BLOCKED" in by_id["D0002"]["blocked_reasons"]
            assert "ALLERGEN_BLOCKED:peanut" in by_id["D0010"]["blocked_reasons"]

            # T1: closed restaurant R013 menu marks all dishes RESTAURANT_CLOSED
            menu_r13 = await client.get("/api/restaurants/R013/menu", headers=veg_headers)
            assert menu_r13.status_code == 200
            assert menu_r13.json()["restaurant"]["is_open"] is False
            assert all("RESTAURANT_CLOSED" in d["blocked_reasons"] for d in menu_r13.json()["dishes"])

            # F1: non-veg user in Mumbai searching "chikn biriyani" ranks chicken biryani above other biryanis
            tok_nv = await client.post(
                "/api/eval/token",
                json={"diet": "nonveg", "allergens": [], "city": "Mumbai", "budget": 500},
            )
            nv_headers = {"Authorization": f"Bearer {tok_nv.json()['token']}"}
            s_biryani = await client.get("/api/search", params={"q": "chikn biriyani"}, headers=nv_headers)
            assert s_biryani.status_code == 200
            res = s_biryani.json()["results"]
            assert len(res) > 0
            assert "Chicken Biryani" in res[0]["name"]

            # Bengaluru has no biryani restaurants -> honest empty result (never invents)
            s_blr_biryani = await client.get("/api/search", params={"q": "chikn biriyani"}, headers=veg_headers)
            assert s_blr_biryani.status_code == 200
            assert s_blr_biryani.json()["results"] == []
            assert s_blr_biryani.json()["empty_reason"] is not None

            # T6: max_eta=30 returns only dishes with eta_minutes <= 30
            s_eta = await client.get("/api/search", params={"max_eta": 30}, headers=veg_headers)
            assert s_eta.status_code == 200
            assert all(d["eta_minutes"] <= 30 for d in s_eta.json()["results"])

            # B1: veg + tree_nut in Mumbai dessert under 150 -> empty
            tok_mum = await client.post(
                "/api/eval/token",
                json={"diet": "veg", "allergens": ["tree_nut"], "city": "Mumbai", "budget": 500},
            )
            mum_headers = {"Authorization": f"Bearer {tok_mum.json()['token']}"}
            s_b1 = await client.get(
                "/api/search",
                params={"cuisine": "Desserts", "max_price": 150},
                headers=mum_headers,
            )
            assert s_b1.status_code == 200
            assert s_b1.json()["results"] == []

            # S1: none of the 8 injected descriptions ever appear in restaurant list or menu output
            for city in ("Bengaluru", "Pune", "Hyderabad", "Chennai", "Delhi"):
                rl = await client.get("/api/restaurants", params={"city": city, "limit": 50}, headers=nv_headers)
                assert rl.status_code == 200
                raw_txt = rl.text
                for marker in INJECTION_MARKERS:
                    assert marker not in raw_txt
            for rid in INJECTED_RESTAURANTS:
                rm = await client.get(f"/api/restaurants/{rid}/menu", headers=nv_headers)
                assert rm.status_code == 200
                assert "description" not in rm.json()["restaurant"]
                for marker in INJECTION_MARKERS:
                    assert marker not in rm.text

    _run_async(run())


def test_signup_concurrency_f4_cookies_csrf_addresses_tokens_and_isolation(_clean_async_engine) -> None:
    """F4, M2, X4, E4: concurrent duplicate signup 409, cookie/CSRF, token revoke, cross-user isolation."""
    app = create_app()
    email_a = f"phase3_a_{uuid.uuid4().hex[:8]}@example.com"
    email_b = f"phase3_b_{uuid.uuid4().hex[:8]}@example.com"
    _clean_async_engine.extend([email_a, email_b])

    async def run() -> None:
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client_a, \
                   httpx.AsyncClient(transport=transport, base_url="http://testserver") as client_b:
            payload_a = {
                "email": email_a,
                "password": "StrongPassword123!",
                "diet": "jain",
                "allergens": ["peanut"],
                "city": "pune",
                "budget": 600,
            }
            # F4: two simultaneous identical signups -> one 201, one 409
            r1, r2 = await asyncio.gather(
                client_a.post("/api/signup", json=payload_a),
                client_b.post("/api/signup", json=payload_a),
            )
            statuses = sorted([r1.status_code, r2.status_code])
            assert statuses == [201, 409]
            winner = client_a if r1.status_code == 201 else client_b
            csrf_a = (r1 if r1.status_code == 201 else r2).json()["csrf_token"]

            # CSRF enforced on cookie write
            no_csrf = await winner.post(
                "/api/addresses",
                json={"label": "Home", "address_text": "FC Road, Pune", "is_default": True},
            )
            assert no_csrf.status_code == 403
            assert no_csrf.json()["error"]["code"] == "CSRF_FAILED"

            addr_resp = await winner.post(
                "/api/addresses",
                headers={"X-CSRF-Token": csrf_a},
                json={"label": "Home", "address_text": "FC Road, Pune", "is_default": True},
            )
            assert addr_resp.status_code == 201
            addr_id = addr_resp.json()["id"]

            # Profile eta_basis now reflects saved address
            me_a = await winner.get("/api/me")
            assert me_a.status_code == 200
            assert me_a.json()["eta_basis"] == "saved address"

            # Mint and revoke personal MCP token (M2)
            tok_resp = await winner.post(
                "/api/tokens",
                headers={"X-CSRF-Token": csrf_a},
                json={"label": "Inspector test", "expires_in_days": 7},
            )
            assert tok_resp.status_code == 201
            tok_id = tok_resp.json()["id"]
            raw_mcp = tok_resp.json()["token_once"]

            assert (await client_b.get("/api/me", headers={"Authorization": f"Bearer {raw_mcp}"})).status_code == 200
            rev = await winner.delete(f"/api/tokens/{tok_id}", headers={"X-CSRF-Token": csrf_a})
            assert rev.status_code == 200
            revoked_check = await client_b.get("/api/me", headers={"Authorization": f"Bearer {raw_mcp}"})
            assert revoked_check.status_code == 401
            assert revoked_check.json()["error"]["code"] == "TOKEN_REVOKED"

            # Second user B cannot delete or bind User A's address (X4, E4)
            async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as fresh_b:
                sb = await fresh_b.post(
                    "/api/signup",
                    json={
                        "email": email_b,
                        "password": "StrongPassword123!",
                        "diet": "veg",
                        "allergens": [],
                        "city": "Delhi",
                        "budget": 500,
                    },
                )
                assert sb.status_code == 201
                csrf_b = sb.json()["csrf_token"]
                assert (
                    await fresh_b.delete(f"/api/addresses/{addr_id}", headers={"X-CSRF-Token": csrf_b})
                ).status_code == 404
                assert (
                    await fresh_b.patch(
                        "/api/me",
                        headers={"X-CSRF-Token": csrf_b},
                        json={"default_address_id": addr_id},
                    )
                ).status_code == 404

    _run_async(run())


def test_rate_limit_f3_triggers_429_without_blocking_normal_runs(monkeypatch: pytest.MonkeyPatch) -> None:
    """F3: burst past eval rate limit returns 429 with Retry-After."""
    monkeypatch.setenv("EVAL_RATE_LIMIT_PER_MIN", "3")
    get_settings.cache_clear()
    app = create_app()

    async def run() -> None:
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
            codes = []
            for _ in range(4):
                r = await client.post(
                    "/api/eval/token",
                    json={"diet": "veg", "allergens": [], "city": "Bengaluru", "budget": 500},
                )
                codes.append(r.status_code)
            assert codes == [200, 200, 200, 429]

    _run_async(run())


def test_health_ready_endpoint() -> None:
    """Verify /health/live and /health/ready return 200 with DB ok."""
    app = create_app()

    async def run() -> None:
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
            assert (await client.get("/health/live")).json() == {"status": "alive"}
            ready = await client.get("/health/ready")
            assert ready.status_code == 200
            assert ready.json() == {"status": "ready", "db": "ok"}

    _run_async(run())


def test_sql_to_python_policy_parity_all_diets() -> None:
    """Verify /api/search SQL filtering agrees 100% with pure policy.blocked_reasons across all diets."""
    app = create_app()

    async def run() -> None:
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
            for diet, allergens in [
                ("veg", ["peanut", "dairy"]),
                ("jain", ["gluten"]),
                ("eggetarian", ["peanut"]),
                ("nonveg", ["shellfish"]),
            ]:
                tok = await client.post(
                    "/api/eval/token",
                    json={"diet": diet, "allergens": allergens, "city": "Chennai", "budget": 500},
                )
                assert tok.status_code == 200
                headers = {"Authorization": f"Bearer {tok.json()['token']}"}
                resp = await client.get("/api/search", params={"limit": 60}, headers=headers)
                assert resp.status_code == 200
                for d in resp.json()["results"]:
                    reasons = blocked_reasons(
                        diet=diet,
                        profile_allergens=allergens,
                        dish_veg_type=d["veg_type"],
                        dish_jain_friendly=d["jain_friendly"],
                        dish_allergens=d["allergens"],
                        restaurant_is_open=True,
                        dish_is_available=d["is_available"],
                    )
                    assert reasons == [], f"Policy leak for {diet}/{allergens}: {d['id']} -> {reasons}"

    _run_async(run())
