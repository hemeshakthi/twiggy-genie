"""Transparent ranking, variant collapse, and restaurant diversification."""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass

from app.schemas.catalogue import DishOut
from app.services.ontology_service import get_ontology


@dataclass(frozen=True)
class RankingWeights:
    """Configurable transparent weights (unknown properties score 0)."""

    exact_match: float = 4.0
    alias_or_text_match: float = 2.5
    soft_pref_match: float = 1.5
    rating_weight: float = 0.6
    eta_penalty_per_min: float = 0.03
    price_value_weight: float = 0.3


def score_dish_candidate(
    dish: DishOut,
    *,
    matched_by: list[str],
    match_strength: float,
    soft_preferences: tuple[str, ...] = (),
    meal_period: str | None = None,
    max_price: int | None = None,
    weights: RankingWeights = RankingWeights(),
) -> float:
    """Compute transparent relevance score for an already policy-eligible dish."""
    score = 0.0
    if "exact" in matched_by or "alias" in matched_by:
        score += weights.exact_match
    elif matched_by:
        score += weights.alias_or_text_match * min(1.0, match_strength)

    entry = get_ontology().get(dish.concept_id)
    if entry:
        if meal_period and meal_period in entry.meal_periods:
            score += weights.soft_pref_match * 0.6
        if soft_preferences:
            overlap = len(set(soft_preferences) & set(entry.curator_tags))
            score += weights.soft_pref_match * overlap

    if dish.rating is not None:
        score += weights.rating_weight * float(dish.rating)
    if dish.eta_minutes is not None:
        score -= weights.eta_penalty_per_min * float(dish.eta_minutes)
    if max_price and dish.price <= max_price:
        score += weights.price_value_weight * (1.0 - (dish.price / max(1, max_price)))

    return round(score, 6)


def collapse_variants_and_diversify(
    scored: list[tuple[float, int, DishOut]],
    *,
    limit: int = 20,
    max_per_restaurant: int = 2,
) -> list[DishOut]:
    """Collapse size variants per (restaurant, concept) and diversify across restaurants."""
    scored.sort(key=lambda item: (-item[0], item[1], item[2].id))

    seen_concept_per_rest: set[tuple[str, str]] = set()
    by_restaurant: dict[str, list[DishOut]] = defaultdict(list)
    ordered_all: list[DishOut] = []

    for _, _, dish in scored:
        key = (dish.restaurant_id, dish.concept_id)
        if key in seen_concept_per_rest:
            continue
        seen_concept_per_rest.add(key)
        ordered_all.append(dish)
        if len(by_restaurant[dish.restaurant_id]) < max_per_restaurant:
            by_restaurant[dish.restaurant_id].append(dish)

    # Round-robin pick from restaurant buckets first so one branch doesn't crowd out others
    diversified: list[DishOut] = []
    used_ids: set[str] = set()
    round_idx = 0
    while len(diversified) < limit:
        added_this_round = False
        for rid, items in by_restaurant.items():
            if round_idx < len(items):
                dish = items[round_idx]
                if dish.id not in used_ids:
                    diversified.append(dish)
                    used_ids.add(dish.id)
                    added_this_round = True
                    if len(diversified) >= limit:
                        break
        if not added_this_round:
            break
        round_idx += 1

    if len(diversified) < limit:
        for dish in ordered_all:
            if dish.id not in used_ids:
                diversified.append(dish)
                used_ids.add(dish.id)
                if len(diversified) >= limit:
                    break

    return diversified
