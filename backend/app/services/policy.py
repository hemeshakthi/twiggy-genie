"""Deterministic dietary, allergen, availability, and opening-hours policy engine."""

from __future__ import annotations

from datetime import datetime, time
from typing import Iterable
from zoneinfo import ZoneInfo

IST = ZoneInfo("Asia/Kolkata")

ALLERGENS: frozenset[str] = frozenset(
    {"dairy", "gluten", "peanut", "tree_nut", "soy", "egg", "shellfish"}
)

ALLOWED_DIETS: dict[str, tuple[str, ...]] = {
    "veg": ("veg",),
    "eggetarian": ("veg", "egg"),
    "nonveg": ("veg", "egg", "nonveg"),
    "jain": ("veg",),
}


def blocked_reasons(
    *,
    diet: str,
    profile_allergens: Iterable[str],
    dish_veg_type: str,
    dish_jain_friendly: bool,
    dish_allergens: Iterable[str],
    restaurant_is_open: bool,
    dish_is_available: bool = True,
    extra_exclude_allergens: Iterable[str] = (),
) -> list[str]:
    """Return deterministic block codes for a dish/restaurant under user restrictions."""
    reasons: list[str] = []
    if not restaurant_is_open:
        reasons.append("RESTAURANT_CLOSED")
    if not dish_is_available:
        reasons.append("DISH_UNAVAILABLE")

    allowed_veg_types = ALLOWED_DIETS.get(diet, ("veg",))
    if dish_veg_type not in allowed_veg_types or (diet == "jain" and not dish_jain_friendly):
        reasons.append("DIET_BLOCKED")

    combined_exclusions = set(profile_allergens) | set(extra_exclude_allergens)
    for allergen in sorted(combined_exclusions & set(dish_allergens)):
        reasons.append(f"ALLERGEN_BLOCKED:{allergen}")
    return reasons


def sql_eligibility_params(
    *,
    diet: str,
    profile_allergens: Iterable[str],
    extra_exclude_allergens: Iterable[str] = (),
) -> tuple[list[str], bool, list[str]]:
    """Return normalized (allowed_veg_types, require_jain, excluded_allergens) for SQL parity."""
    allowed = list(ALLOWED_DIETS.get(diet, ("veg",)))
    require_jain = diet == "jain"
    excluded = sorted(set(profile_allergens) | set(extra_exclude_allergens))
    return allowed, require_jain, excluded


def parse_open_hours_ist(
    open_hours: str,
    now_ist: datetime | None = None,
) -> tuple[bool, str | None]:
    """Check whether current IST time falls within HH:MM-HH:MM (supports overnight e.g. 18:00-02:00)."""
    parts = open_hours.strip().split("-")
    if len(parts) != 2:
        return True, None

    try:
        start_h, start_m = (int(x) for x in parts[0].split(":"))
        end_h, end_m = (int(x) for x in parts[1].split(":"))
        start_t = time(start_h, start_m)
        end_t = time(end_h, end_m)
    except ValueError:
        return True, None

    current = (now_ist or datetime.now(IST)).astimezone(IST).time()
    if start_t <= end_t:
        within = start_t <= current < end_t
    else:
        # Overnight window such as 18:00-02:00
        within = current >= start_t or current < end_t

    warning = (
        None
        if within
        else f"Outside published hours ({open_hours} IST); live kitchen status is not verified."
    )
    return within, warning
