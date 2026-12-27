"""Structured QueryIntent parsing: deterministic rules + optional closed-list Gemini concept selection."""

from __future__ import annotations

import json
import re
from typing import Any

from pydantic import ValidationError

from app.agent.llm_adapter import GeminiAdapter, LLMUnavailableError
from app.intelligence.intent_schema import QueryIntent
from app.intelligence.restriction_guard import GuardResult
from app.services.ontology_service import closed_vocabulary_prompt_block, get_ontology

_CUISINE_KEYWORDS: dict[str, str] = {
    "south indian": "South Indian",
    "north indian": "North Indian",
    "indo chinese": "Chinese",
    "indo-chinese": "Chinese",
    "chinese": "Chinese",
    "street food": "Street Food",
    "chaat": "Street Food",
    "healthy": "Healthy",
    "seafood": "Seafood",
    "desserts": "Desserts",
    "dessert": "Desserts",
}

_MEAL_KEYWORDS = ("breakfast", "lunch", "snacks", "dinner")
_SOFT_TAG_KEYWORDS = ("light", "filling", "creamy", "crispy", "mild", "healthy", "sweet")
_VAGUE_PATTERNS = re.compile(
    r"^\s*(?:something\s+nice|anything\s+good|surprise\s+me|hungry|food|"
    r"kuch\s+(?:acha|accha|tasty|badhiya|bhi)(?:\s+(?:dikhao|batao|bhejo|do))?|"
    r"mast\s+khana(?:\s+dikhao)?|bhookh\s+lagi(?:\s+hai)?)\s*[.!?]*$",
    re.IGNORECASE,
)
_REFERENT_RE = re.compile(r"\b(the\s+(first|second|third|last)\s+one|that\s+one|it|pehla|pehle\s+wala|doosra)\b", re.IGNORECASE)

_FILTER_STRIP_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"\b(?:i\s+am|i'm|im)\s+(?:allergic\s+to\s+[^,.!?]+|vegetarian|veg|vegan|jain|eggetarian)\b", re.IGNORECASE),
    re.compile(r"\b(?:allergic\s+to|allergy\s+to|free\s+of|without|exclude|avoid|bina)\s+[^,.!?]+?(?:\bsauce\b|\bke\b)?(?=[,.!?]|$|\s+(?:under|below|within|for|masala|lemon|paneer|idli|dosa|biryani|rice|noodles|curry))", re.IGNORECASE),
    re.compile(r"\b(?:no)\s+(?:peanuts?|groundnuts?|tree\s*nuts?|cashews?|almonds?|dairy|milk|eggs?|gluten|soy|soya|shellfish)\b", re.IGNORECASE),
    re.compile(r"\b(?:moongfali|mungfali|verkadalai|peanut|dairy|egg|soy|gluten|shellfish|dahi|doodh|kaju|badam)\s+(?:nahi(?:\s+chahiye)?|naa|vendaam|vendam|mat\s+dalna|mat\s+dalo|mat\s+rakhna)\b", re.IGNORECASE),
    re.compile(r"\b(?:eggless|dairy[-\s]?free|nut[-\s]?free|peanut[-\s]?free|soy[-\s]?free|gluten[-\s]?free|shellfish[-\s]?free)\b", re.IGNORECASE),
    re.compile(r"\b(?:under|below|less\s+than|max|within|budget(?:\s+is)?)\s*(?:rs\.?|inr|₹)?\s*\d{2,5}\b", re.IGNORECASE),
    re.compile(r"\b\d{2,5}\s*(?:rupees|rupaye|rs|inr)?\s*(?:se\s+kam|ke\s+andar|ke\s+neeche|tak|mein|kulla|or\s+less)\b", re.IGNORECASE),
    re.compile(r"\b(?:that\s+arrives\s+in|arrives\s+in|within|under|in|max)?\s*(?:\d{1,3}\s*(?:min|mins|minutes)|half\s+an\s+hour(?:\s+ke\s+andar)?)\b", re.IGNORECASE),
    re.compile(r"\bnot\s+non[-\s]?veg\b|\bshakahari\b|\bkaaram\s+venum\b|\bkam\s+mirchi\b|\bkam\s+teekha\b", re.IGNORECASE),
    re.compile(r"\bfor\s+(?:one|two|three|four|five|\d+)\s*(?:people|persons)?\b", re.IGNORECASE),
    re.compile(r"\b(?:add|order|get\s+me|mangwao|mangwa\s+do|bhejo|lagao)\s+(?:one|two|three|four|five|six|ten|ek|do|teen|chaar|char|paanch|panch|\d{1,2})\b", re.IGNORECASE),
    re.compile(r"\b(?:ek|do|teen|chaar|char|paanch|panch)\s+(?:plate|plates)?\b", re.IGNORECASE),
    re.compile(r"\b(?:order|get\s+me|i\s+want|please|plz|pls|food|a|an|something|add|mangwao|mangwa\s+do|bhejo|dikhao|dikha\s+do|lagao|chahiye|karo|kar\s+do|mujhe|mere\s+liye)\b", re.IGNORECASE),
)


def extract_food_phrase(cleaned_text: str) -> str:
    """Strip budget, ETA, restriction, and polite filler clauses to isolate core dish/cuisine words."""
    s = cleaned_text
    for pat in _FILTER_STRIP_PATTERNS:
        s = pat.sub(" ", s)
    s = re.sub(r"[,.;:!?]+", " ", s)
    return " ".join(s.strip().split())


def _match_cuisine(low: str) -> str | None:
    for kw, cuisine in _CUISINE_KEYWORDS.items():
        if re.search(rf"\b{re.escape(kw)}\b", low):
            return cuisine
    return None


def _match_meal(low: str) -> str | None:
    for meal in _MEAL_KEYWORDS:
        if re.search(rf"\b{meal}\b", low):
            return meal
    return None


def _match_concepts_from_ontology(low: str) -> list[str]:
    """Deterministically map explicit dish names, aliases, or tags to closed concept_ids."""
    ontology = get_ontology()
    hits: list[tuple[int, str]] = []
    for cid, entry in ontology.items():
        names = [entry.canonical_name.lower(), *entry.all_search_aliases]
        for term in names:
            if re.search(rf"\b{re.escape(term)}s?\b", low):
                hits.append((len(term), cid))
                break
    hits.sort(key=lambda x: (-x[0], x[1]))
    seen: list[str] = []
    for _, cid in hits:
        if cid not in seen:
            seen.append(cid)
    return seen


def parse_intent_deterministic(text: str, guard: GuardResult) -> QueryIntent:
    """Fast, zero-LLM structured QueryIntent parser for rules-only & fallback paths."""
    low = guard.cleaned_text.lower()
    actions: list[str] = []

    if re.search(r"\b(?:my\s+usual|order\s+my\s+usual|mera\s+usual|same\s+usual|repeat\s+(?:my\s+)?usual|usual\s+(?:order|mangwao|karo|bhejo|dikhao))\b", low):
        actions.append("usual")
    if re.search(r"\b(cancel(?:\s+karo|\s+kar\s+do)?|radd)\b", low):
        actions.append("cancel")
    if re.search(r"\b(track(?:\s+karo)?|where\s+is\s+my\s+order|order\s+status|mera\s+order\s+kaha|order\s+kahan|kaha\s+pahuncha)\b", low):
        actions.append("track")
    if re.search(r"\b(view\s+cart|show\s+cart|my\s+cart|cart\s+dikhao|mera\s+cart)\b", low):
        actions.append("view_cart")
    if re.search(r"\b(preview|bill\s+dikhao|total\s+batao|order\s+review)\b", low):
        actions.append("preview")
    if re.search(r"\b(remove|delete|hatao|hatado|hata\s+do|nikal\s+do)\b", low):
        actions.append("remove")

    swap_from: str | None = None
    swap_to: str | None = None
    swap_match = re.search(
        r"\b(?:swap|replace|exchange)\s+(?:the\s+)?(.+?)\s+(?:for|with|to)\s+(.+)$",
        low,
    )
    if swap_match:
        actions = ["swap"]
        swap_from = swap_match.group(1).strip(" .,!?")
        swap_to = swap_match.group(2).strip(" .,!?")

    ref_match = _REFERENT_RE.search(low)
    refers_to = ref_match.group(1).lower() if ref_match else None

    if re.search(r"\b(make\s+it|change\s+quantity|set\s+quantity)\b", low) or (
        guard.quantity is not None and re.search(r"\bkar\s+do\b", low) and "swap" not in actions
    ):
        actions.append("set_quantity")
    if (
        re.search(r"\b(add|order|get\s+me|mangwao|mangwa\s+do|bhejo|lagao)\b", low)
        and "set_quantity" not in actions
        and "usual" not in actions
        and "swap" not in actions
    ):
        if _match_concepts_from_ontology(low) or refers_to is not None:
            actions.append("add")
        elif not actions:
            actions.append("search")

    if not actions:
        actions = ["clarify"] if (_VAGUE_PATTERNS.match(low) or guard.ambiguities) else ["search"]

    cuisine = _match_cuisine(low)
    meal = _match_meal(low)
    is_comparison = bool(re.search(r"\b(like|similar\s+to)\b.*\b(but|spicier|milder|veg|vegetarian)\b", low))
    concept_source = swap_to if (swap_to and "swap" in actions) else low
    concepts = [] if is_comparison else _match_concepts_from_ontology(concept_source)
    soft_prefs = [t for t in _SOFT_TAG_KEYWORDS if re.search(rf"\b{t}\b", low)]
    if re.search(r"\bprotein\b", low) and "protein_rich" not in soft_prefs:
        soft_prefs.append("protein_rich")
    if re.search(r"\bsnack\b", low) and meal is None:
        meal = "snacks"

    # Comparison anchor inference when user asks "like butter chicken but veg"
    if is_comparison and "butter chicken" in low and cuisine is None:
        cuisine = "North Indian"
        if "creamy" not in soft_prefs:
            soft_prefs.append("creamy")
    elif is_comparison and "paneer butter masala" in low and cuisine is None:
        cuisine = "North Indian"

    rest_match = re.search(r"\bfrom\s+([A-Za-z0-9\s]+?)(?:,|\.|$|\bunder\b|\bwith\b)", guard.cleaned_text, re.IGNORECASE)
    rest_query = rest_match.group(1).strip() if rest_match else None

    ambiguities = list(guard.ambiguities)
    if _VAGUE_PATTERNS.match(low):
        ambiguities.append("vague_request")
    if re.search(r"^\s*make\s+it\s+\w+\s*$", low) and refers_to is None:
        refers_to = "it"

    return QueryIntent(
        actions=actions,  # type: ignore[arg-type]
        concept_ids=concepts,  # type: ignore[arg-type]
        restaurant_query=rest_query,
        cuisine=cuisine,
        meal_period=meal,  # type: ignore[arg-type]
        quantity=guard.quantity,
        diet=guard.diet,  # type: ignore[arg-type]
        exclude_allergens=sorted(guard.exclude_allergens),  # type: ignore[arg-type]
        max_price=guard.max_price,
        price_scope=guard.price_scope,  # type: ignore[arg-type]
        max_eta=guard.max_eta,
        min_spice=guard.min_spice,
        max_spice=guard.max_spice,
        soft_preferences=soft_prefs,
        refers_to=refers_to,
        swap_from=swap_from,
        swap_to=swap_to,
        ambiguities=ambiguities,
    )


def semantic_concept_candidates(intent: QueryIntent) -> list[str]:
    """Deterministically expand semantic tags/cuisine/meal into ontology concepts when LLM is unavailable."""
    if intent.concept_ids:
        return list(intent.concept_ids)
    ontology = get_ontology()
    tags = set(intent.soft_preferences)
    if intent.min_spice and intent.min_spice >= 3:
        tags.add("spicy_dish")
    scored: list[tuple[int, str]] = []
    for cid, entry in ontology.items():
        if intent.cuisine and entry.curator_category != intent.cuisine:
            continue
        score = 0
        if intent.meal_period and intent.meal_period in entry.meal_periods:
            score += 1
        overlap = len(tags & set(entry.curator_tags))
        score += overlap * 2
        if intent.cuisine and entry.curator_category == intent.cuisine:
            score += 1
        if score >= 2 or (intent.cuisine and not tags and not intent.meal_period):
            scored.append((score, cid))
    scored.sort(key=lambda x: (-x[0], x[1]))
    return [cid for _, cid in scored[:12]]


async def parse_intent_with_llm(
    text: str,
    guard: GuardResult,
    adapter: GeminiAdapter | None,
) -> tuple[QueryIntent, dict[str, Any]]:
    """Run closed-list LLM concept selection + QueryIntent extraction with bounded repair & fallback."""
    det = parse_intent_deterministic(text, guard)
    if adapter is None:
        return det, {"used_llm": False, "tokens": 0, "latency_ms": 0.0}

    vocab = closed_vocabulary_prompt_block()
    system_prompt = (
        "You extract structured food search intents for Twiggy Genie. "
        "Select concept_ids ONLY from this closed list (never invent IDs or descriptions):\n"
        f"{vocab}\n"
        "Return strict JSON matching the schema. Do not override user safety restrictions."
    )
    schema = {
        "type": "OBJECT",
        "properties": {
            "concept_ids": {"type": "ARRAY", "items": {"type": "STRING"}},
            "cuisine": {"type": "STRING"},
            "meal_period": {"type": "STRING"},
            "soft_preferences": {"type": "ARRAY", "items": {"type": "STRING"}},
            "ambiguities": {"type": "ARRAY", "items": {"type": "STRING"}},
        },
        "required": ["concept_ids", "soft_preferences", "ambiguities"],
    }

    prompt = (
        f"User request: {guard.cleaned_text}\n"
        "Pick up to 6 most relevant concept_ids from the closed list "
        "(prefer exact/substitute/tag matches; return [] if the dish is unavailable like sushi/pizza/burger)."
    )
    total_tokens = 0
    total_latency = 0.0

    for attempt in range(2):
        try:
            resp = await adapter.generate(
                prompt,
                system_instruction=system_prompt,
                response_schema=schema,
                temperature=0.0,
                max_output_tokens=256,
            )
            total_tokens += resp.total_tokens or 0
            total_latency += resp.latency_ms
            data = json.loads(resp.text)
            raw_cids = list(data.get("concept_ids") or [])
            merged = det.model_copy(
                update={
                    "concept_ids": list(dict.fromkeys([*det.concept_ids, *raw_cids])),
                    "soft_preferences": list(
                        dict.fromkeys([*det.soft_preferences, *(data.get("soft_preferences") or [])])
                    ),
                }
            )
            # Strict Pydantic validation enforces closed 46-concept vocabulary
            validated = QueryIntent.model_validate(merged.model_dump())
            return validated, {
                "used_llm": True,
                "model": resp.model,
                "tokens": total_tokens,
                "latency_ms": total_latency,
            }
        except (ValidationError, ValueError, json.JSONDecodeError) as exc:
            if attempt == 0:
                prompt = f"Fix JSON and select ONLY valid concept_ids from the list. Error: {exc}\nRequest: {guard.cleaned_text}"
                continue
            break
        except LLMUnavailableError:
            break

    fallback_cids = semantic_concept_candidates(det)
    fallback_intent = det.model_copy(update={"concept_ids": fallback_cids}) if fallback_cids else det
    return fallback_intent, {"used_llm": False, "tokens": total_tokens, "latency_ms": total_latency, "fallback": True}
