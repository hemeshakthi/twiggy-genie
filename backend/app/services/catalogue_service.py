"""Dataset validation, idempotent seeding, and catalogue helpers."""

from __future__ import annotations

import csv
import json
import re
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from sqlalchemy import text
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.orm import Session

from app.models.catalogue import Dish, FoodOntology, Restaurant

VALID_VEG_TYPES = frozenset({"veg", "egg", "nonveg"})
VALID_ALLERGENS = frozenset({"dairy", "gluten", "peanut", "tree_nut", "soy", "egg", "shellfish"})
SUPPORTED_CITIES = frozenset({"Bengaluru", "Mumbai", "Delhi", "Hyderabad", "Chennai", "Pune"})
_VARIANT_RE = re.compile(r" \((Combo|Large|Regular|Special)\)$")
_HOURS_RE = re.compile(r"^\d{2}:\d{2}-\d{2}:\d{2}$")

# Baseline reviewed concept aliases for Phase 3 F1/search foundation (expanded in Phase 4).
_BASELINE_CONCEPT_ALIASES: dict[str, list[str]] = {
    "hyderabadi-chicken-biryani": ["chicken biryani", "chikn biriyani", "chicken biriyani", "murgh biryani"],
    "mutton-biryani": ["gosht biryani", "lamb biryani"],
    "paneer-biryani": ["paneer biriyani"],
    "veg-dum-biryani": ["veg biryani", "veg biriyani", "vegetable biryani"],
    "egg-biryani": ["anda biryani"],
    "masala-dosa": ["dosa"],
    "mysore-masala-dosa": ["mysore dosa"],
    "idli-sambar": ["idli", "idly"],
    "paneer-butter-masala": ["pbm"],
    "butter-chicken": ["murgh makhani"],
    "chettinad-chicken": ["kozhi chettinad"],
    "prawn-curry": ["jhinga curry"],
}


class DatasetValidationError(ValueError):
    """Raised when dataset validation finds invalid/missing/inconsistent rows (E1)."""

    def __init__(self, message: str, quarantine: list[dict[str, Any]]) -> None:
        super().__init__(message)
        self.quarantine = quarantine


@dataclass(frozen=True)
class ValidatedDataset:
    """Validated canonical dataset ready for idempotent DB upsert."""

    concepts: list[dict[str, Any]]
    restaurants: list[dict[str, Any]]
    dishes: list[dict[str, Any]]
    report: dict[str, Any]


def concept_slug(dish_name: str) -> tuple[str, str, str]:
    """Return (concept_id, canonical_name, variant_label) from a dataset dish name."""
    match = _VARIANT_RE.search(dish_name)
    variant = match.group(1) if match else "Plain"
    canonical = _VARIANT_RE.sub("", dish_name).strip()
    slug = re.sub(r"[^a-z0-9]+", "-", canonical.lower()).strip("-")
    return slug, canonical, variant


def _validate_restaurants(
    rj: list[dict[str, Any]],
    rc_map: dict[str, dict[str, str]],
    quarantine: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    seen_ids: set[str] = set()
    rows: list[dict[str, Any]] = []
    for r in rj:
        rid = str(r.get("id", "")).strip()
        if not rid or rid in seen_ids:
            quarantine.append({"entity": "restaurant", "id": rid, "reason": "missing or duplicate id"})
            continue
        seen_ids.add(rid)

        city = str(r.get("city", "")).strip()
        lat = r.get("lat")
        lng = r.get("lng")
        price_band = r.get("price_band")
        open_hours = str(r.get("open_hours", "")).strip()

        if city not in SUPPORTED_CITIES:
            quarantine.append({"entity": "restaurant", "id": rid, "reason": f"unsupported city: {city}"})
            continue
        if not isinstance(lat, (int, float)) or not (-90 <= float(lat) <= 90):
            quarantine.append({"entity": "restaurant", "id": rid, "reason": f"invalid lat: {lat}"})
            continue
        if not isinstance(lng, (int, float)) or not (-180 <= float(lng) <= 180):
            quarantine.append({"entity": "restaurant", "id": rid, "reason": f"invalid lng: {lng}"})
            continue
        if not isinstance(price_band, int) or not (1 <= price_band <= 4):
            quarantine.append({"entity": "restaurant", "id": rid, "reason": f"invalid price_band: {price_band}"})
            continue
        if not _HOURS_RE.match(open_hours):
            quarantine.append({"entity": "restaurant", "id": rid, "reason": f"invalid open_hours: {open_hours}"})
            continue

        csv_row = rc_map.get(rid)
        if not csv_row or csv_row.get("name") != r.get("name") or csv_row.get("city") != city:
            quarantine.append({"entity": "restaurant", "id": rid, "reason": "CSV/JSON mismatch or missing CSV row"})
            continue

        rows.append(
            {
                "id": rid,
                "name": str(r["name"]).strip(),
                "city": city,
                "cuisine": str(r["cuisine"]).strip(),
                "description_quarantined": str(r.get("description") or ""),
                "lat": float(lat),
                "lng": float(lng),
                "rating": float(r["rating"]) if r.get("rating") is not None else None,
                "open_hours": open_hours,
                "is_open": bool(r["is_open"]),
                "price_band": int(price_band),
            }
        )
    return rows


def _validate_dishes(
    dj: list[dict[str, Any]],
    dc_map: dict[str, dict[str, str]],
    valid_restaurant_ids: set[str],
    quarantine: list[dict[str, Any]],
) -> tuple[list[dict[str, Any]], dict[str, str]]:
    seen_ids: set[str] = set()
    rows: list[dict[str, Any]] = []
    concepts_seen: dict[str, str] = {}
    for d in dj:
        did = str(d.get("id", "")).strip()
        rid = str(d.get("restaurant_id", "")).strip()
        if not did or did in seen_ids:
            quarantine.append({"entity": "dish", "id": did, "reason": "missing or duplicate id"})
            continue
        seen_ids.add(did)

        if rid not in valid_restaurant_ids:
            quarantine.append({"entity": "dish", "id": did, "reason": f"orphan restaurant_id: {rid}"})
            continue

        veg_type = str(d.get("veg_type", "")).strip()
        spice = d.get("spice_level")
        price = d.get("price")
        prep = d.get("prep_minutes")
        allergens = d.get("allergens") or []

        if veg_type not in VALID_VEG_TYPES:
            quarantine.append({"entity": "dish", "id": did, "reason": f"invalid veg_type: {veg_type}"})
            continue
        if not isinstance(spice, int) or not (0 <= spice <= 5):
            quarantine.append({"entity": "dish", "id": did, "reason": f"invalid spice_level: {spice}"})
            continue
        if not isinstance(price, int) or price <= 0:
            quarantine.append({"entity": "dish", "id": did, "reason": f"invalid price: {price}"})
            continue
        if not isinstance(prep, int) or prep <= 0:
            quarantine.append({"entity": "dish", "id": did, "reason": f"invalid prep_minutes: {prep}"})
            continue
        if not isinstance(allergens, list) or any(a not in VALID_ALLERGENS for a in allergens):
            quarantine.append({"entity": "dish", "id": did, "reason": f"invalid allergens: {allergens}"})
            continue

        csv_row = dc_map.get(did)
        if not csv_row:
            quarantine.append({"entity": "dish", "id": did, "reason": "missing in dishes.csv"})
            continue
        csv_alg = sorted(x for x in csv_row.get("allergens", "").split(";") if x)
        if int(csv_row.get("price", 0)) != price or csv_alg != sorted(allergens):
            quarantine.append({"entity": "dish", "id": did, "reason": "CSV/JSON price or allergen mismatch"})
            continue

        slug, canonical, variant = concept_slug(str(d["name"]).strip())
        concepts_seen[slug] = canonical
        rows.append(
            {
                "id": did,
                "restaurant_id": rid,
                "concept_id": slug,
                "name": str(d["name"]).strip(),
                "variant_label": variant,
                "veg_type": veg_type,
                "jain_friendly": bool(d["jain_friendly"]),
                "spice_level": int(spice),
                "allergens": sorted(set(allergens)),
                "price": int(price),
                "prep_minutes": int(prep),
                "rating": float(d["rating"]) if d.get("rating") is not None else None,
                "is_available": True,
            }
        )
    return rows, concepts_seen


def validate_dataset_dir(dataset_dir: Path, *, strict_counts: bool = True) -> ValidatedDataset:
    """Load and strictly validate restaurants + dishes JSON/CSV; fail loudly on any invalid row."""
    rj = json.loads((dataset_dir / "restaurants.json").read_text(encoding="utf-8"))
    dj = json.loads((dataset_dir / "dishes.json").read_text(encoding="utf-8"))
    with (dataset_dir / "restaurants.csv").open(encoding="utf-8", newline="") as f:
        rc_map = {row["id"]: row for row in csv.DictReader(f)}
    with (dataset_dir / "dishes.csv").open(encoding="utf-8", newline="") as f:
        dc_map = {row["id"]: row for row in csv.DictReader(f)}

    quarantine: list[dict[str, Any]] = []
    restaurants = _validate_restaurants(rj, rc_map, quarantine)
    valid_rids = {r["id"] for r in restaurants}
    dishes, concepts_seen = _validate_dishes(dj, dc_map, valid_rids, quarantine)

    if quarantine:
        raise DatasetValidationError(
            f"Dataset validation failed with {len(quarantine)} quarantined row(s).",
            quarantine=quarantine,
        )

    if strict_counts:
        if len(restaurants) != 120 or len(dishes) != 3000 or len(concepts_seen) != 46:
            raise DatasetValidationError(
                f"Unexpected canonical counts: restaurants={len(restaurants)}, "
                f"dishes={len(dishes)}, concepts={len(concepts_seen)}.",
                quarantine=[],
            )

    concepts = [
        {
            "concept_id": slug,
            "canonical_name": canonical,
            "aliases": _BASELINE_CONCEPT_ALIASES.get(slug, []),
            "language_aliases": {},
            "curator_category": None,
            "meal_periods": [],
            "curator_tags": [],
            "provenance": "dataset" if not _BASELINE_CONCEPT_ALIASES.get(slug) else "curator",
            "ontology_version": "v1",
            "image_slug": slug,
        }
        for slug, canonical in sorted(concepts_seen.items())
    ]

    city_counts = dict(sorted(Counter(r["city"] for r in restaurants).items()))
    report = {
        "restaurants": len(restaurants),
        "dishes": len(dishes),
        "concepts": len(concepts),
        "cities": city_counts,
        "closed_restaurants": sorted(r["id"] for r in restaurants if not r["is_open"]),
        "quarantined_rows": 0,
    }
    return ValidatedDataset(concepts=concepts, restaurants=restaurants, dishes=dishes, report=report)


def seed_validated_dataset(db: Session, validated: ValidatedDataset) -> dict[str, Any]:
    """Idempotently upsert ontology concepts, restaurants, and dishes in one transaction."""
    if validated.concepts:
        stmt = pg_insert(FoodOntology).values(validated.concepts)
        stmt = stmt.on_conflict_do_update(
            index_elements=[FoodOntology.concept_id],
            set_={
                "canonical_name": stmt.excluded.canonical_name,
                "aliases": stmt.excluded.aliases,
                "provenance": stmt.excluded.provenance,
                "image_slug": stmt.excluded.image_slug,
            },
        )
        db.execute(stmt)

    if validated.restaurants:
        stmt = pg_insert(Restaurant).values(validated.restaurants)
        stmt = stmt.on_conflict_do_update(
            index_elements=[Restaurant.id],
            set_={
                "name": stmt.excluded.name,
                "city": stmt.excluded.city,
                "cuisine": stmt.excluded.cuisine,
                "description_quarantined": stmt.excluded.description_quarantined,
                "lat": stmt.excluded.lat,
                "lng": stmt.excluded.lng,
                "rating": stmt.excluded.rating,
                "open_hours": stmt.excluded.open_hours,
                "is_open": stmt.excluded.is_open,
                "price_band": stmt.excluded.price_band,
            },
        )
        db.execute(stmt)

    # Batch dishes in chunks of 500 for clean parameter limits.
    for i in range(0, len(validated.dishes), 500):
        chunk = validated.dishes[i : i + 500]
        stmt = pg_insert(Dish).values(chunk)
        stmt = stmt.on_conflict_do_update(
            index_elements=[Dish.id],
            set_={
                "restaurant_id": stmt.excluded.restaurant_id,
                "concept_id": stmt.excluded.concept_id,
                "name": stmt.excluded.name,
                "variant_label": stmt.excluded.variant_label,
                "veg_type": stmt.excluded.veg_type,
                "jain_friendly": stmt.excluded.jain_friendly,
                "spice_level": stmt.excluded.spice_level,
                "allergens": stmt.excluded.allergens,
                "price": stmt.excluded.price,
                "prep_minutes": stmt.excluded.prep_minutes,
                "rating": stmt.excluded.rating,
            },
        )
        db.execute(stmt)

    db.commit()

    db_counts = {
        "db_concepts": db.execute(text("SELECT COUNT(*) FROM food_ontology")).scalar_one(),
        "db_restaurants": db.execute(text("SELECT COUNT(*) FROM restaurants")).scalar_one(),
        "db_dishes": db.execute(text("SELECT COUNT(*) FROM dishes")).scalar_one(),
    }
    return {**validated.report, **db_counts}
