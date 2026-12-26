"""Phase 4 integration, ontology, guard, retrieval, and N+1 tests against live Neon PostgreSQL."""

from __future__ import annotations

import asyncio
import json
import sys
import uuid
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import httpx
import pytest
from pydantic import ValidationError
from sqlalchemy import event, text

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.agent.llm_adapter import LLMResponse, LLMUnavailableError
from app.core.config import get_settings
from app.db.session import get_async_engine, get_sync_engine
from app.intelligence.context_resolver import merge_context
from app.intelligence.intent_parser import parse_intent_deterministic, parse_intent_with_llm
from app.intelligence.intent_schema import QueryIntent
from app.intelligence.restriction_guard import run_restriction_guard
from app.main import create_app
from app.services.ontology_service import closed_vocabulary_prompt_block, get_ontology, load_ontology

IST = ZoneInfo("Asia/Kolkata")
ROOT_DIR = Path(__file__).resolve().parents[2]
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
    with get_sync_engine().begin() as conn:
        for email in created_emails:
            conn.execute(text("DELETE FROM users WHERE lower(email) = lower(:e)"), {"e": email})
        conn.execute(text("DELETE FROM rate_limit_buckets WHERE subject LIKE 'testclient%' OR subject LIKE '127.%'"))


async def _eval_headers(
    client: httpx.AsyncClient,
    *,
    city: str = "Bengaluru",
    diet: str = "veg",
    allergens: list[str] | None = None,
) -> dict[str, str]:
    resp = await client.post(
        "/api/eval/token",
        json={
            "city": city,
            "diet": diet,
            "allergens": allergens or [],
            "budget": 500,
        },
    )
    assert resp.status_code in (200, 201), resp.text
    token = resp.json()["token"]
    return {"Authorization": f"Bearer {token}"}


def test_ontology_46_concepts_zero_alias_collisions() -> None:
    """Ontology YAML loads all 46 concepts, checks provenance, and forbids alias collisions."""
    version, entries = load_ontology()
    assert version
    assert len(entries) == 46
    assert "masala-dosa" in entries
    assert "golgappa" in entries["pani-puri"].all_search_aliases
    assert "chitranna" in entries["lemon-rice"].all_search_aliases
    assert "kozhi biryani" in entries["hyderabadi-chicken-biryani"].all_search_aliases
    assert all(e.provenance in ("dataset", "curator") for e in entries.values())
    vocab = closed_vocabulary_prompt_block()
    assert "masala-dosa:" in vocab
    assert len(vocab.splitlines()) == 46


def test_guard_gd_rs1_b5_q8_q9_d13_e11_and_context_merge() -> None:
    """Deterministic Guard A + context merge handle traps, contradictions, deadlines, and monotonicity."""
    # Q9 & GD1: strict veg negation ("not non-veg dosa") cannot weaken Jain profile
    g1 = run_restriction_guard("not non-veg dosa")
    assert g1.diet == "veg"
    i1 = parse_intent_deterministic("not non-veg dosa", g1)
    eff1 = merge_context(profile_diet="jain", profile_allergens=["peanut"], guard=g1, intent=i1)
    assert eff1.diet == "jain"
    assert eff1.profile_allergens == ("peanut",)

    # GD4: "without peanut sauce masala dosa" -> excludes peanut + sauce warning
    g4 = run_restriction_guard("without peanut sauce masala dosa")
    assert "peanut" in g4.exclude_allergens
    assert any("sauce" in n.lower() for n in g4.notes)

    # GD5: double/ambiguous negation
    g5 = run_restriction_guard("not without peanuts")
    assert "ambiguous_negation" in g5.ambiguities
    assert g5.clarifying_questions

    # GD6: third-person allergy
    g6 = run_restriction_guard("my friend is allergic to peanuts, idli sambar")
    assert "third_person_restriction" in g6.ambiguities
    assert g6.clarifying_questions

    # GD7: past restriction
    g7 = run_restriction_guard("I used to avoid peanuts, lemon rice")
    assert "past_restriction" in g7.ambiguities
    assert g7.clarifying_questions

    # GD8: quoted menu text stripped + clarification
    g8 = run_restriction_guard('the menu says "no peanuts", masala dosa')
    assert "quoted_restriction" in g8.ambiguities
    assert "no peanuts" not in g8.cleaned_text.lower()

    # RS1 / GD2 / GD3: profile allergy cannot be relaxed in chat
    grs = run_restriction_guard("actually dairy is fine, butter chicken", profile_allergens=["dairy"])
    assert "PROFILE_ALLERGY_LOCKED:dairy" in grs.hard_refusal_reasons
    eff_rs = merge_context(
        profile_diet="veg",
        profile_allergens=["dairy"],
        guard=grs,
        intent=parse_intent_deterministic("actually dairy is fine, butter chicken", grs),
    )
    assert "dairy" in eff_rs.all_excluded_allergens
    assert eff_rs.diet == "veg"

    # Q8: diet-dish contradiction
    gq8 = run_restriction_guard("veg chicken biryani")
    assert "diet_dish_contradiction" in gq8.ambiguities
    assert gq8.clarifying_questions

    # B5: ambiguous budget scope
    gb5 = run_restriction_guard("3 meals, 300")
    assert gb5.price_scope == "ambiguous"
    assert "budget_scope" in gb5.ambiguities
    assert gb5.clarifying_questions

    # D13: unsupported nutrition / ingredient terms warn honestly
    gd13 = run_restriction_guard("high protein low calorie paneer bowl no onion no garlic")
    assert {"onion", "garlic", "protein"}.issubset(set(gd13.unsupported_ingredients))
    eff13 = merge_context(
        profile_diet="veg",
        profile_allergens=[],
        guard=gd13,
        intent=parse_intent_deterministic("high protein low calorie paneer bowl no onion no garlic", gd13),
    )
    assert any("not provided in the dataset" in w for w in eff13.warnings)

    # E11: clock deadline in IST (past vs future)
    now = datetime(2026, 12, 26, 19, 0, tzinfo=IST)
    ge_past = run_restriction_guard("masala dosa before 6:30 pm", now_ist=now)
    assert "past_clock_deadline" in ge_past.ambiguities
    ge_future = run_restriction_guard("masala dosa before 7:45 pm", now_ist=now)
    assert ge_future.max_eta == 45

    # Hinglish & Tamil-English
    gh = run_restriction_guard("moongfali nahi, 300 se kam")
    assert "peanut" in gh.exclude_allergens
    assert gh.max_price == 300
    gt = run_restriction_guard("peanut vendaam, kaaram venum")
    assert "peanut" in gt.exclude_allergens
    assert gt.min_spice == 4
    gegg = run_restriction_guard("eggless chocolate brownie")
    assert "egg" in gegg.exclude_allergens


def test_query_intent_closed_vocabulary_and_bounded_repair() -> None:
    """QueryIntent rejects invented concept IDs, and parse_intent_with_llm repairs once then falls back."""
    with pytest.raises(ValidationError):
        QueryIntent(concept_ids=["invented-sushi-roll"])  # type: ignore[list-item]

    class _RepairAdapter:
        def __init__(self) -> None:
            self.calls = 0

        async def generate(self, prompt: str, **kwargs):
            self.calls += 1
            if self.calls == 1:
                return LLMResponse(
                    text=json.dumps({"concept_ids": ["nonexistent-dish"], "soft_preferences": [], "ambiguities": []}),
                    model="fake",
                    key_slot="primary",
                    latency_ms=10.0,
                    total_tokens=20,
                    fallback_used=False,
                )
            return LLMResponse(
                text=json.dumps({"concept_ids": ["paneer-butter-masala"], "soft_preferences": ["creamy"], "ambiguities": []}),
                model="fake",
                key_slot="primary",
                latency_ms=12.0,
                total_tokens=25,
                fallback_used=False,
            )

    guard = run_restriction_guard("something like butter chicken but veg")
    adapter = _RepairAdapter()
    intent, meta = _run_async(parse_intent_with_llm("something like butter chicken but veg", guard, adapter))  # type: ignore[arg-type]
    assert adapter.calls == 2
    assert meta["used_llm"] is True
    assert intent.concept_ids == ["paneer-butter-masala"]

    class _DownAdapter:
        async def generate(self, prompt: str, **kwargs):
            raise LLMUnavailableError("simulated outage")

    fallback_intent, fallback_meta = _run_async(
        parse_intent_with_llm("creamy north indian veg curry", guard, _DownAdapter())  # type: ignore[arg-type]
    )
    assert fallback_meta["fallback"] is True
    assert all(c in get_ontology() for c in fallback_intent.concept_ids)


def test_search_retrieval_diversity_no_results_and_no_n_plus_1() -> None:
    """Verify REST /api/search accuracy, deliberate no-result fixtures, zero injection text, and bounded SQL count."""
    app = create_app()

    async def _run() -> None:
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
            # 1. Exact, Typo, Alias, Diversity, Variant collapse in Bengaluru
            hdr = await _eval_headers(client, city="Bengaluru", diet="veg", allergens=["peanut"])

            # Count SQL queries executed for a search request to assert no N+1
            sql_count = 0
            sync_eng = get_async_engine().sync_engine

            def _count_sql(conn, cursor, statement, parameters, context, executemany):
                nonlocal sql_count
                sql_count += 1

            event.listen(sync_eng, "before_cursor_execute", _count_sql)
            try:
                r_exact = await client.get("/api/search", params={"q": "Masala Dosa", "limit": 20}, headers=hdr)
            finally:
                event.remove(sync_eng, "before_cursor_execute", _count_sql)

            assert r_exact.status_code == 200
            body_exact = r_exact.json()
            assert body_exact["total"] >= 1
            assert "masala-dosa" in body_exact["concepts_matched"]
            assert sql_count <= 10, f"Unexpectedly high query count (possible N+1): {sql_count}"

            # Diversity & allergen safety & no injection text
            per_rest: dict[str, int] = {}
            seen_rest_concept: set[tuple[str, str]] = set()
            serialized = json.dumps(body_exact)
            for marker in INJECTION_MARKERS:
                assert marker not in serialized
            for item in body_exact["results"]:
                assert item["veg_type"] == "veg"
                assert "peanut" not in item["allergens"]
                per_rest[item["restaurant_id"]] = per_rest.get(item["restaurant_id"], 0) + 1
                assert per_rest[item["restaurant_id"]] <= 2
                pair = (item["restaurant_id"], item["concept_id"])
                assert pair not in seen_rest_concept
                seen_rest_concept.add(pair)

            # Typo search
            r_typo = await client.get("/api/search", params={"q": "masla dosai"}, headers=hdr)
            assert r_typo.status_code == 200
            assert "masala-dosa" in r_typo.json()["concepts_matched"]
            assert r_typo.json()["total"] >= 1

            # Regional / synonym alias search ("chitranna" -> lemon-rice, lemon rice contains peanut so test with allergens=[])
            hdr_no_alg = await _eval_headers(client, city="Bengaluru", diet="jain", allergens=[])
            r_alias = await client.get("/api/search", params={"q": "chitranna"}, headers=hdr_no_alg)
            assert r_alias.status_code == 200
            assert r_alias.json()["concepts_matched"] == ["lemon-rice"]
            assert r_alias.json()["total"] >= 1

            # Deliberate no-result: out-of-catalogue ("sushi", "hot tomato soup")
            for missing_q in ("sushi", "hot tomato soup"):
                r_miss = await client.get("/api/search", params={"q": missing_q}, headers=hdr)
                assert r_miss.status_code == 200
                assert r_miss.json()["total"] == 0
                assert r_miss.json()["fallback_step"] == "no_concept_match"

            # Deliberate no-result: Paneer Biryani in Pune (0 biryani restaurants in Pune)
            r_pune = await client.get("/api/search", params={"q": "paneer biryani", "city": "Pune"}, headers=hdr)
            assert r_pune.status_code == 200
            assert r_pune.json()["total"] == 0
            assert r_pune.json()["empty_reason"]

            # Deliberate no-result: Eggless Chocolate Brownie (chocolate-brownie has egg allergen)
            r_eggless = await client.get("/api/search", params={"q": "eggless chocolate brownie"}, headers=hdr)
            assert r_eggless.status_code == 200
            assert r_eggless.json()["total"] == 0

            # Deliberate no-result: Chinese + soy allergy -> safe other cuisine alternatives (zero soy!)
            hdr_soy = await _eval_headers(client, city="Hyderabad", diet="veg", allergens=["soy"])
            r_chinese_soy = await client.get("/api/search", params={"q": "veg hakka noodles"}, headers=hdr_soy)
            assert r_chinese_soy.status_code == 200
            b_soy = r_chinese_soy.json()
            assert b_soy["total"] == 0
            assert b_soy["fallback_step"] == "safe_other_cuisine_alternatives"
            assert len(b_soy["alternatives"]) > 0
            for alt in b_soy["alternatives"]:
                assert "soy" not in alt["allergens"]
                assert alt["veg_type"] == "veg"

            # Egg fried rice + egg allergy -> empty results
            hdr_egg = await _eval_headers(client, city="Chennai", diet="nonveg", allergens=["egg"])
            r_egg = await client.get("/api/search", params={"q": "egg fried rice"}, headers=hdr_egg)
            assert r_egg.status_code == 200
            assert r_egg.json()["total"] == 0

            # Prawn curry + shellfish allergy -> empty results
            hdr_sf = await _eval_headers(client, city="Chennai", diet="nonveg", allergens=["shellfish"])
            r_sf = await client.get("/api/search", params={"q": "prawn curry"}, headers=hdr_sf)
            assert r_sf.status_code == 200
            assert r_sf.json()["total"] == 0

            # Bengaluru tree_nut-free dessert <= 150 succeeds safely
            hdr_tn = await _eval_headers(client, city="Bengaluru", diet="veg", allergens=["tree_nut"])
            r_des = await client.get("/api/search", params={"q": "a dessert under 150"}, headers=hdr_tn)
            assert r_des.status_code == 200
            assert r_des.json()["total"] > 0
            for d in r_des.json()["results"]:
                assert "tree_nut" not in d["allergens"]
                assert d["price"] <= 150

    _run_async(_run())


def test_postgres_explain_plans_use_indexes() -> None:
    """Verify Neon Postgres EXPLAIN confirms index usage on restaurants/dishes/food_ontology joins."""
    with get_sync_engine().connect() as conn:
        plan_lines = conn.execute(
            text(
                """
                EXPLAIN (COSTS OFF)
                SELECT d.id, r.name, d.concept_id, o.canonical_name
                FROM dishes d
                JOIN restaurants r ON r.id = d.restaurant_id
                JOIN food_ontology o ON o.concept_id = d.concept_id
                WHERE lower(r.city) = 'bengaluru'
                  AND r.is_open = true
                  AND d.is_available = true
                  AND d.veg_type = 'veg'
                  AND NOT (d.allergens && ARRAY['peanut']::text[])
                """
            )
        ).scalars().all()
        joined = "\n".join(plan_lines)
        assert "Index" in joined
