"""Validate and idempotently seed Twiggy dataset into PostgreSQL (Neon)."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from sqlalchemy.orm import Session

from app.db.session import get_sync_engine
from app.services.catalogue_service import (
    DatasetValidationError,
    seed_validated_dataset,
    validate_dataset_dir,
)


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate and seed Twiggy dataset.")
    parser.add_argument("--dataset", type=Path, default=ROOT / "dataset")
    parser.add_argument("--report", type=Path, default=None)
    args = parser.parse_args()

    try:
        validated = validate_dataset_dir(args.dataset, strict_counts=True)
    except DatasetValidationError as exc:
        payload = {"status": "failed", "error": str(exc), "quarantine": exc.quarantine}
        print(json.dumps(payload, indent=2))
        return 1

    with Session(get_sync_engine()) as db:
        report = seed_validated_dataset(db, validated)
    report["status"] = "ok"

    out = json.dumps(report, indent=2)
    print(out)
    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(out + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
