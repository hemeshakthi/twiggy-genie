"""Merge Guard A, QueryIntent, and authoritative server profile/cart context."""

from __future__ import annotations

from dataclasses import dataclass, field

from app.intelligence.intent_schema import QueryIntent
from app.intelligence.restriction_guard import GuardResult

_DIET_RANK = {"nonveg": 0, "eggetarian": 1, "veg": 2, "jain": 3}


@dataclass(frozen=True)
class EffectiveConstraints:
    """Authoritative merged constraints passed to search/policy (never weakened by LLM)."""

    diet: str
    profile_allergens: tuple[str, ...]
    order_allergens: tuple[str, ...]
    all_excluded_allergens: tuple[str, ...]
    max_price: int | None
    price_scope: str | None
    max_eta: int | None
    min_spice: int | None
    max_spice: int | None
    cuisine: str | None
    meal_period: str | None
    soft_preferences: tuple[str, ...]
    concept_ids: tuple[str, ...]
    needs_clarification: bool
    clarifying_questions: tuple[str, ...] = field(default_factory=tuple)
    warnings: tuple[str, ...] = field(default_factory=tuple)
    unsupported_ingredients: tuple[str, ...] = field(default_factory=tuple)


def _stricter_diet(*candidates: str | None) -> str:
    valid = [c for c in candidates if c in _DIET_RANK]
    if not valid:
        return "veg"
    return max(valid, key=lambda d: _DIET_RANK[d])


def merge_context(
    *,
    profile_diet: str,
    profile_allergens: list[str] | tuple[str, ...],
    order_allergens: list[str] | tuple[str, ...] = (),
    order_diet: str | None = None,
    guard: GuardResult,
    intent: QueryIntent,
) -> EffectiveConstraints:
    """Combine server profile, order exclusions, Guard A, and QueryIntent deterministically."""
    # Profile diet and allergens are strictly monotonic (never loosened in chat).
    eff_diet = _stricter_diet(profile_diet, order_diet, guard.diet, intent.diet)

    prof_alg = tuple(sorted(set(profile_allergens)))
    ord_alg_set = set(order_allergens) | set(guard.exclude_allergens) | set(intent.exclude_allergens)
    ord_alg_set -= set(prof_alg)
    ord_alg = tuple(sorted(ord_alg_set))
    all_alg = tuple(sorted(set(prof_alg) | ord_alg_set))

    questions = list(guard.clarifying_questions)
    if "vague_request" in intent.ambiguities and not questions:
        questions.append("What kind of cuisine, spice level, or budget are you in the mood for?")

    warnings = list(guard.notes)
    if guard.unsupported_ingredients:
        ings = ", ".join(guard.unsupported_ingredients)
        warnings.append(
            f"Ingredient/nutrition metadata ({ings}) is not provided in the dataset and cannot be verified."
        )

    return EffectiveConstraints(
        diet=eff_diet,
        profile_allergens=prof_alg,
        order_allergens=ord_alg,
        all_excluded_allergens=all_alg,
        max_price=guard.max_price or intent.max_price,
        price_scope=guard.price_scope or intent.price_scope,
        max_eta=guard.max_eta or intent.max_eta,
        min_spice=guard.min_spice if guard.min_spice is not None else intent.min_spice,
        max_spice=guard.max_spice if guard.max_spice is not None else intent.max_spice,
        cuisine=intent.cuisine,
        meal_period=intent.meal_period,
        soft_preferences=tuple(intent.soft_preferences),
        concept_ids=tuple(intent.concept_ids),
        needs_clarification=bool(questions),
        clarifying_questions=tuple(dict.fromkeys(questions)),
        warnings=tuple(dict.fromkeys(warnings)),
        unsupported_ingredients=tuple(guard.unsupported_ingredients),
    )
