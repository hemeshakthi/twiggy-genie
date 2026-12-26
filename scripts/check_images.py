"""Validate Twiggy 46-concept food images, build WebP + srcset derivatives, and optionally generate contact sheets."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import pathlib
import sys

from PIL import Image, ImageDraw, UnidentifiedImageError

ROOT = pathlib.Path(__file__).resolve().parents[1]
IMG_DIR = ROOT / "images"
PUBLIC_WEB_DIR = ROOT / "frontend" / "public" / "images" / "web"
DATASET_DISHES = ROOT / "dataset" / "dishes.json"


def build_contact_sheet(
    pairs: list[tuple[str, pathlib.Path]],
    out_path: pathlib.Path,
    cols: int = 6,
    thumb_w: int = 240,
    thumb_h: int = 180,
) -> None:
    """Create a labelled contact sheet grid for human visual review."""
    if not pairs:
        return
    rows = math.ceil(len(pairs) / cols)
    label_h = 26
    pad = 12
    cell_w = thumb_w + pad
    cell_h = thumb_h + label_h + pad
    sheet = Image.new("RGB", (cols * cell_w + pad, rows * cell_h + pad), (250, 248, 243))
    draw = ImageDraw.Draw(sheet)

    for idx, (slug, img_path) in enumerate(pairs):
        r, c = divmod(idx, cols)
        x = pad + c * cell_w
        y = pad + r * cell_h
        with Image.open(img_path) as im:
            thumb = im.convert("RGB").resize((thumb_w, thumb_h), Image.Resampling.LANCZOS)
        sheet.paste(thumb, (x, y))
        draw.text((x + 4, y + thumb_h + 6), slug, fill=(23, 33, 28))

    out_path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out_path, "PNG", optimize=True)


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate Twiggy dish images & build WebPs.")
    parser.add_argument(
        "--contact-sheet",
        type=pathlib.Path,
        default=None,
        help="Optional PNG output path for a contact sheet of present raw images.",
    )
    parser.add_argument(
        "--allow-unreviewed",
        action="store_true",
        help="Still report unreviewed count, but allow exit 0 when generating WebPs before owner review.",
    )
    args = parser.parse_args()

    manifest_path = IMG_DIR / "manifest.json"
    items = json.loads(manifest_path.read_text(encoding="utf-8"))
    dataset_ids = {
        row["id"] for row in json.loads(DATASET_DISHES.read_text(encoding="utf-8"))
    }

    missing: list[str] = []
    invalid: list[str] = []
    unsourced: list[str] = []
    unreviewed: list[str] = []
    duplicates: dict[str, list[str]] = {}
    seen_ids: set[str] = set()
    present_raws: list[tuple[str, pathlib.Path]] = []

    (IMG_DIR / "web").mkdir(parents=True, exist_ok=True)
    PUBLIC_WEB_DIR.mkdir(parents=True, exist_ok=True)

    for item in items:
        slug = item["slug"]
        for dish_id in item.get("dish_ids", []):
            if dish_id in seen_ids:
                invalid.append(f"duplicate dish mapping: {dish_id}")
            seen_ids.add(dish_id)

        candidates = sorted(
            list((IMG_DIR / "raw").glob(f"{slug}.png"))
            + list((IMG_DIR / "raw").glob(f"{slug}.jpg"))
            + list((IMG_DIR / "raw").glob(f"{slug}.jpeg"))
        )
        if not candidates:
            missing.append(slug)
            continue

        raw = candidates[0]
        try:
            with Image.open(raw) as im:
                im.verify()
            with Image.open(raw) as im:
                rgb = im.convert("RGB")
                if rgb.width < 600 or rgb.height < 450:
                    invalid.append(f"{slug}: too small ({rgb.width}x{rgb.height})")
                    continue
                ratio = rgb.width / max(1, rgb.height)
                if not (1.15 <= ratio <= 1.55):
                    invalid.append(
                        f"{slug}: expected ~4:3 landscape (got {rgb.width}x{rgb.height}, ratio={ratio:.2f})"
                    )
                    continue

                full_im = rgb.copy()
                full_im.thumbnail((1200, 900), Image.Resampling.LANCZOS)
                sm_im = rgb.copy()
                sm_im.thumbnail((480, 360), Image.Resampling.LANCZOS)

                for base_dir in (IMG_DIR, ROOT / "frontend" / "public" / "images"):
                    rel = pathlib.Path(item["file"])
                    out_full = base_dir / rel
                    out_sm = out_full.with_name(f"{out_full.stem}-480w{out_full.suffix}")
                    out_full.parent.mkdir(parents=True, exist_ok=True)
                    full_im.save(out_full, "WEBP", quality=84, method=6)
                    sm_im.save(out_sm, "WEBP", quality=80, method=6)
        except (OSError, UnidentifiedImageError) as exc:
            invalid.append(f"{slug}: {exc}")
            continue

        present_raws.append((slug, raw))
        digest = hashlib.sha256(raw.read_bytes()).hexdigest()
        duplicates.setdefault(digest, []).append(slug)
        if not item.get("source") or not item.get("licence"):
            unsourced.append(slug)
        if item.get("reviewed") is not True:
            unreviewed.append(slug)

    if seen_ids != dataset_ids:
        diff_missing = len(dataset_ids - seen_ids)
        diff_extra = len(seen_ids - dataset_ids)
        invalid.append(
            f"dataset mismatch: missing_from_manifest={diff_missing}, extra_in_manifest={diff_extra}"
        )

    dup_groups = [v for v in duplicates.values() if len(v) > 1]
    if args.contact_sheet and present_raws:
        build_contact_sheet(present_raws, args.contact_sheet)
        print(f"contact_sheet={args.contact_sheet} ({len(present_raws)} tiles)")

    print(
        f"concepts={len(items)} | mapped_dish_ids={len(seen_ids)} | raw_present={len(present_raws)}"
    )
    print(
        f"missing={len(missing)} | invalid={len(invalid)} | missing_source_or_terms={len(unsourced)} | unreviewed={len(unreviewed)} | duplicate_files={len(dup_groups)}"
    )
    for label, values in [
        ("MISSING", missing),
        ("INVALID", invalid),
        ("UNSOURCED", unsourced),
        ("UNREVIEWED", unreviewed),
        ("DUPLICATES", dup_groups),
    ]:
        if values:
            print(f"{label}: {values}")

    complete = not (missing or invalid or unsourced or dup_groups or (unreviewed and not args.allow_unreviewed))
    print("COMPLETE" if complete else "NOT COMPLETE")
    return 0 if complete else 1


if __name__ == "__main__":
    raise SystemExit(main())
