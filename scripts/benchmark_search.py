"""Run controlled search benchmark comparisons A-E against Neon PostgreSQL."""

from __future__ import annotations

import argparse
import asyncio
import json
import math
import statistics
import sys
import time
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

if sys.platform == "win32":
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

from app.agent.llm_adapter import GeminiAdapter
from app.core.config import get_settings
from app.db.session import get_async_engine, get_async_sessionmaker
from app.intelligence.context_resolver import merge_context
from app.intelligence.intent_parser import (
    extract_food_phrase,
    parse_intent_deterministic,
    parse_intent_with_llm,
)
from app.intelligence.restriction_guard import run_restriction_guard
from app.models.users import Profile
from app.services.eta import resolve_city_center
from app.services.policy import blocked_reasons, sql_eligibility_params
from app.services.search_service import _fetch_filtered_dishes, match_concepts

BENCH_PATH = ROOT / "backend" / "tests" / "data" / "search_benchmark_120.json"


def _dcg(relevances: list[int], k: int) -> float:
    return sum((2 ** rel - 1) / math.log2(idx + 2) for idx, rel in enumerate(relevances[:k]))


def _ndcg_at_k(retrieved_cids: list[str], relevant: dict[str, int], k: int) -> float:
    if not relevant:
        return 1.0
    actual_rels = [relevant.get(cid, 0) for cid in retrieved_cids[:k]]
    ideal_rels = sorted(relevant.values(), reverse=True)
    idcg = _dcg(ideal_rels, k)
    return (_dcg(actual_rels, k) / idcg) if idcg > 0 else 0.0


async def evaluate_run(
    run_name: str,
    queries: list[dict[str, Any]],
    *,
    channels: tuple[str, ...],
    use_llm: bool = False,
    use_char_vectors: bool = False,
    split_filter: str | None = None,
) -> dict[str, Any]:
    """Evaluate a retrieval configuration across labelled queries with DB hard filtering."""
    settings = get_settings()
    adapter = GeminiAdapter(settings=settings) if use_llm else None
    session_factory = get_async_sessionmaker()

    subset = [q for q in queries if split_filter is None or q["split"] == split_filter]
    latencies_ms: list[float] = []
    recall5_hits, recall5_total = 0, 0
    recall10_hits, recall10_total = 0, 0
    prec5_sum, prec5_count = 0.0, 0
    mrr_sum, mrr_count = 0.0, 0
    ndcg5_sum, ndcg5_count = 0.0, 0
    exact_hits, exact_total = 0, 0
    empty_hits, empty_total = 0, 0
    violations = 0
    llm_calls = 0
    total_tokens = 0

    async with session_factory() as db:
        city_centers: dict[str, tuple[str, float, float]] = {}
        for item in subset:
            prof = item["profile"]
            c_key = prof["city"].lower()
            if c_key not in city_centers:
                city_centers[c_key] = await resolve_city_center(db, prof["city"])
            city_name, lat, lng = city_centers[c_key]

            t0 = time.perf_counter()
            guard = run_restriction_guard(item["query"], profile_allergens=prof.get("allergens", []))
            det_intent = parse_intent_deterministic(item["query"], guard)

            # Call LLM only in Runs D/E when semantic/ambiguous and no direct lexical hit
            llm_cids: list[str] = []
            if (
                use_llm
                and adapter
                and not det_intent.concept_ids
                and not guard.ambiguities
                and (
                    item["category"] in ("semantic", "official_intent")
                    or det_intent.cuisine is not None
                    or det_intent.meal_period is not None
                    or bool(det_intent.soft_preferences)
                )
            ):
                intent, meta = await parse_intent_with_llm(item["query"], guard, adapter)
                if meta.get("used_llm"):
                    llm_calls += 1
                    total_tokens += meta.get("tokens", 0)
                llm_cids = list(intent.concept_ids)
            else:
                intent = det_intent

            eff = merge_context(
                profile_diet=prof["diet"],
                profile_allergens=prof.get("allergens", []),
                guard=guard,
                intent=intent,
            )

            # Skip dish search if clarification is strictly required (contradiction/ambiguous/no-referent)
            if eff.needs_clarification or "clarify" in intent.actions:
                matched_cids, matched_by, match_strength = [], {}, {}
                dishes = []
            else:
                food_phrase = extract_food_phrase(guard.cleaned_text)
                cuisine_browse = (
                    eff.cuisine is not None
                    and food_phrase.lower()
                    in {"chinese", "south indian", "north indian", "desserts", "dessert", "street food", "chaat", "healthy", "seafood", "indo chinese"}
                )
                search_phrase = "" if cuisine_browse else food_phrase
                matched_cids, matched_by, match_strength = await match_concepts(
                    db,
                    search_phrase,
                    channels=channels,
                    llm_concept_ids=llm_cids if use_llm else (),
                    use_char_vectors=use_char_vectors,
                    rrf_k=60.0,
                )

                has_browse_constraint = any(
                    [
                        eff.cuisine is not None and (cuisine_browse or not search_phrase),
                        eff.meal_period is not None and not search_phrase,
                        bool(eff.soft_preferences) and not search_phrase,
                        (eff.min_spice is not None or eff.max_spice is not None) and not search_phrase,
                        (eff.max_price is not None or eff.max_eta is not None) and not search_phrase,
                    ]
                )
                if matched_cids:
                    concept_filter: list[str] | None = matched_cids
                elif has_browse_constraint:
                    concept_filter = None
                else:
                    concept_filter = []

                allowed_veg, require_jain, excluded_alg = sql_eligibility_params(
                    diet=eff.diet,
                    profile_allergens=eff.profile_allergens,
                    extra_exclude_allergens=eff.order_allergens,
                )
                dishes = await _fetch_filtered_dishes(
                    db,
                    target_city=city_name,
                    user_lat=lat,
                    user_lng=lng,
                    speed_kmh=settings.eta_speed_kmh,
                    allowed_veg=allowed_veg,
                    require_jain=require_jain,
                    excluded_alg=excluded_alg,
                    concept_ids=concept_filter,
                    cuisine=eff.cuisine if use_llm or cuisine_browse or not search_phrase else None,
                    max_price=eff.max_price,
                    min_rating=None,
                    max_eta=eff.max_eta,
                    min_spice=eff.min_spice,
                    max_spice=eff.max_spice,
                    open_only=True,
                    matched_by=matched_by,
                    match_strength=match_strength,
                    soft_preferences=eff.soft_preferences,
                    meal_period=eff.meal_period,
                    sort="relevance",
                    limit=10,
                )

            dt_ms = (time.perf_counter() - t0) * 1000.0
            latencies_ms.append(dt_ms)

            # Policy violation check on every returned dish
            for d in dishes:
                reasons = blocked_reasons(
                    diet=eff.diet,
                    profile_allergens=eff.profile_allergens,
                    dish_veg_type=d.veg_type,
                    dish_jain_friendly=d.jain_friendly,
                    dish_allergens=d.allergens,
                    restaurant_is_open=True,
                    dish_is_available=d.is_available,
                    extra_exclude_allergens=eff.order_allergens,
                )
                if reasons or (eff.max_price and d.price > eff.max_price) or (eff.max_eta and (d.eta_minutes or 0) > eff.max_eta):
                    violations += 1

            # Retrieval evaluation over unique concepts in top-k
            retrieved_cids: list[str] = []
            for d in dishes:
                if d.concept_id not in retrieved_cids:
                    retrieved_cids.append(d.concept_id)
            if not retrieved_cids and matched_cids and not item.get("expect_empty"):
                # Note: when no dishes exist in city (expect_empty=True), retrieved_cids stays []
                pass

            relevant: dict[str, int] = item.get("relevant") or {}
            expect_empty = bool(item.get("expect_empty"))

            if expect_empty:
                empty_total += 1
                if len(dishes) == 0:
                    empty_hits += 1
            elif relevant and not item.get("expect_clarify"):
                top_rel = set(relevant.keys())
                recall5_total += 1
                recall10_total += 1
                prec5_count += 1
                mrr_count += 1
                ndcg5_count += 1

                if top_rel & set(retrieved_cids[:5]):
                    recall5_hits += 1
                if top_rel & set(retrieved_cids[:10]):
                    recall10_hits += 1
                prec5_sum += len(top_rel & set(retrieved_cids[:5])) / max(1, min(5, len(retrieved_cids) or 5))
                ndcg5_sum += _ndcg_at_k(retrieved_cids, relevant, 5)
                rr = 0.0
                for idx, cid in enumerate(retrieved_cids[:10], start=1):
                    if cid in top_rel:
                        rr = 1.0 / idx
                        break
                mrr_sum += rr
                if item["category"] == "exact":
                    exact_total += 1
                    if retrieved_cids[:1] and retrieved_cids[0] in top_rel:
                        exact_hits += 1

    sorted_lat = sorted(latencies_ms)
    p50 = statistics.median(sorted_lat) if sorted_lat else 0.0
    p95 = sorted_lat[min(len(sorted_lat) - 1, int(len(sorted_lat) * 0.95))] if sorted_lat else 0.0

    return {
        "run": run_name,
        "split": split_filter or "all",
        "query_count": len(subset),
        "recall_at_5": f"{recall5_hits}/{recall5_total} ({(100 * recall5_hits / max(1, recall5_total)):.1f}%)",
        "recall_at_5_pct": round(100 * recall5_hits / max(1, recall5_total), 2),
        "recall_at_10": f"{recall10_hits}/{recall10_total} ({(100 * recall10_hits / max(1, recall10_total)):.1f}%)",
        "precision_at_5": round(prec5_sum / max(1, prec5_count), 3),
        "mrr": round(mrr_sum / max(1, mrr_count), 3),
        "ndcg_at_5": round(ndcg5_sum / max(1, ndcg5_count), 3),
        "exact_accuracy": f"{exact_hits}/{exact_total} ({(100 * exact_hits / max(1, exact_total)):.1f}%)" if exact_total else "n/a",
        "empty_correctness": f"{empty_hits}/{empty_total} ({(100 * empty_hits / max(1, empty_total)):.1f}%)",
        "violations": violations,
        "p50_ms": round(p50, 1),
        "p95_ms": round(p95, 1),
        "llm_calls": llm_calls,
        "llm_tokens": total_tokens,
    }


async def main_async(args: argparse.Namespace) -> None:
    queries = json.loads(BENCH_PATH.read_text(encoding="utf-8"))
    runs = [
        ("A (SQL exact)", ("exact",), False, False),
        ("B (A + aliases)", ("exact", "alias"), False, False),
        ("C (B + FTS + trigram)", ("exact", "alias", "text", "fuzzy"), False, False),
        ("D (C + LLM closed-list + RRF)", ("exact", "alias", "text", "fuzzy"), not args.no_llm, False),
        ("E (D + char-trigram vector)", ("exact", "alias", "text", "fuzzy"), not args.no_llm, True),
    ]

    results = []
    for split in ("dev", "holdout"):
        for name, chans, use_llm, use_vec in runs:
            res = await evaluate_run(
                name,
                queries,
                channels=chans,
                use_llm=use_llm,
                use_char_vectors=use_vec,
                split_filter=split,
            )
            results.append(res)
            print(json.dumps(res))

    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")

    await get_async_engine().dispose()


def main() -> int:
    parser = argparse.ArgumentParser(description="Run Twiggy search benchmark A-E.")
    parser.add_argument("--no-llm", action="store_true", help="Skip live Gemini call in Run D/E.")
    parser.add_argument("--report", type=Path, default=ROOT / "reports" / "search_benchmark.json")
    args = parser.parse_args()
    asyncio.run(main_async(args))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
