"""Authoritative server-side pricing and confirmation snapshot hashing helpers."""

from __future__ import annotations

import hashlib
import json
from typing import Any, Sequence

HIGH_VALUE_THRESHOLD_INR = 2000

CROSS_CONTACT_WARNING = (
    "Allergen data comes from the restaurant catalogue; kitchens may share preparation "
    "surfaces or oil. Twiggy cannot guarantee zero cross-contact."
)


def compute_line_total(unit_price: int, quantity: int) -> int:
    """Compute exact integer rupee line total (no fake fees, taxes, or discounts)."""
    return int(unit_price) * int(quantity)


def compute_cart_totals(lines: Sequence[tuple[int, int]]) -> tuple[int, int, int]:
    """Return (subtotal, total, item_count) for (unit_price, quantity) pairs."""
    subtotal = sum(compute_line_total(price, qty) for price, qty in lines)
    item_count = sum(int(qty) for _, qty in lines)
    return subtotal, subtotal, item_count


def compute_snapshot_hash(
    *,
    user_id: str,
    restaurant_id: str,
    restaurant_is_open: bool,
    items: Sequence[dict[str, Any]],
    address_snapshot: dict[str, Any],
    effective_diet: str,
    excluded_allergens: Sequence[str],
    max_total: int | None,
) -> str:
    """Compute deterministic SHA-256 digest binding preview state to prices, policy, and address."""
    canonical_items = sorted(
        (
            {
                "dish_id": str(it["dish_id"]),
                "unit_price": int(it["unit_price"]),
                "quantity": int(it["quantity"]),
                "veg_type": str(it["veg_type"]),
                "jain_friendly": bool(it["jain_friendly"]),
                "is_available": bool(it["is_available"]),
                "allergens": sorted(str(a) for a in it.get("allergens", [])),
            }
            for it in items
        ),
        key=lambda x: x["dish_id"],
    )
    payload = {
        "user_id": user_id,
        "restaurant_id": restaurant_id,
        "restaurant_is_open": bool(restaurant_is_open),
        "items": canonical_items,
        "address_snapshot": {
            "id": str(address_snapshot.get("id") or ""),
            "city": str(address_snapshot.get("city") or ""),
            "lat": round(float(address_snapshot.get("lat") or 0.0), 6),
            "lng": round(float(address_snapshot.get("lng") or 0.0), 6),
            "address_text": str(address_snapshot.get("address_text") or ""),
            "eta_basis": str(address_snapshot.get("eta_basis") or ""),
        },
        "effective_diet": effective_diet,
        "excluded_allergens": sorted(str(a) for a in excluded_allergens),
        "max_total": max_total,
    }
    raw = json.dumps(payload, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()
