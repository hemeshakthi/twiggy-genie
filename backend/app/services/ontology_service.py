"""Versioned 46-concept food ontology loader, validator, and lookup helpers."""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any

import yaml

_ONTOLOGY_PATH = Path(__file__).resolve().parents[1] / "data" / "food_ontology.yaml"


@dataclass(frozen=True)
class ConceptEntry:
    """Validated concept record from food_ontology.yaml."""

    concept_id: str
    canonical_name: str
    image_slug: str
    curator_category: str
    meal_periods: tuple[str, ...]
    curator_tags: tuple[str, ...]
    aliases: tuple[str, ...]
    language_aliases: dict[str, tuple[str, ...]]
    provenance: str
    ontology_version: str

    @property
    def all_search_aliases(self) -> list[str]:
        """Return deduplicated lowercase aliases + language aliases."""
        seen: list[str] = []
        for val in self.aliases:
            norm = val.strip().lower()
            if norm and norm not in seen:
                seen.append(norm)
        for lang_list in self.language_aliases.values():
            for val in lang_list:
                norm = val.strip().lower()
                if norm and norm not in seen:
                    seen.append(norm)
        return seen


def load_ontology(path: Path | None = None) -> tuple[str, dict[str, ConceptEntry]]:
    """Load and strictly validate all 46 concepts and unambiguous aliases."""
    target = path or _ONTOLOGY_PATH
    raw: dict[str, Any] = yaml.safe_load(target.read_text(encoding="utf-8"))
    version = str(raw.get("version", "v1"))
    entries: dict[str, ConceptEntry] = {}
    alias_owner: dict[str, str] = {}

    for item in raw.get("concepts", []):
        cid = str(item["concept_id"]).strip()
        cname = str(item["canonical_name"]).strip()
        if cid in entries:
            raise ValueError(f"Duplicate concept_id in ontology: {cid}")

        lang_aliases = {
            k: tuple(str(v).strip().lower() for v in vals)
            for k, vals in (item.get("language_aliases") or {}).items()
        }
        entry = ConceptEntry(
            concept_id=cid,
            canonical_name=cname,
            image_slug=str(item.get("image_slug") or cid),
            curator_category=str(item["curator_category"]),
            meal_periods=tuple(str(x) for x in item.get("meal_periods", [])),
            curator_tags=tuple(str(x) for x in item.get("curator_tags", [])),
            aliases=tuple(str(x).strip().lower() for x in item.get("aliases", [])),
            language_aliases=lang_aliases,
            provenance=str(item.get("provenance", "curator")),
            ontology_version=version,
        )

        # Assert zero alias collisions across concepts
        for alias in [cname.lower(), *entry.all_search_aliases]:
            prev = alias_owner.get(alias)
            if prev is not None and prev != cid:
                raise ValueError(
                    f"Alias collision for '{alias}': mapped to both '{prev}' and '{cid}'."
                )
            alias_owner[alias] = cid

        entries[cid] = entry

    if len(entries) != 46:
        raise ValueError(f"Expected 46 concepts in food_ontology.yaml, found {len(entries)}.")
    return version, entries


@lru_cache(maxsize=1)
def get_ontology() -> dict[str, ConceptEntry]:
    """Return cached map of concept_id -> ConceptEntry."""
    _, entries = load_ontology()
    return entries


def ontology_db_rows() -> list[dict[str, Any]]:
    """Convert YAML ontology into DB upsert dicts for food_ontology table."""
    version, entries = load_ontology()
    return [
        {
            "concept_id": e.concept_id,
            "canonical_name": e.canonical_name,
            "aliases": e.all_search_aliases,
            "language_aliases": {k: list(v) for k, v in e.language_aliases.items()},
            "curator_category": e.curator_category,
            "meal_periods": list(e.meal_periods),
            "curator_tags": list(e.curator_tags),
            "provenance": e.provenance,
            "ontology_version": version,
            "image_slug": e.image_slug,
        }
        for e in entries.values()
    ]


def closed_vocabulary_prompt_block() -> str:
    """Render compact, injection-free closed list of 46 concepts for LLM selection."""
    entries = get_ontology()
    lines = []
    for e in entries.values():
        tags = ", ".join(e.curator_tags)
        meals = "/".join(e.meal_periods)
        lines.append(f"- {e.concept_id}: {e.canonical_name} [{e.curator_category}; {meals}; {tags}]")
    return "\n".join(lines)
