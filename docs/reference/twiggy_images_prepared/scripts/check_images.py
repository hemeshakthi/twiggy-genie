"""Validate Twiggy dish images and create WebP derivatives. Requires Pillow."""
import hashlib, json, pathlib, sys
from PIL import Image, UnidentifiedImageError

ROOT = pathlib.Path(__file__).resolve().parents[1]
IMG = ROOT / "images"
items = json.loads((IMG / "manifest.json").read_text(encoding="utf-8"))
missing, invalid, unsourced, unreviewed, duplicates = [], [], [], [], {}
seen_ids = {}
for item in items:
    slug = item["slug"]
    candidates = sorted(list((IMG / "raw").glob(f"{slug}.png")) +
                        list((IMG / "raw").glob(f"{slug}.jpg")) +
                        list((IMG / "raw").glob(f"{slug}.jpeg")))
    if not candidates:
        missing.append(slug)
        continue
    raw = candidates[0]
    try:
        with Image.open(raw) as im:
            im.verify()
        with Image.open(raw) as im:
            im = im.convert("RGB")
            if im.width < 600 or im.height < 450:
                invalid.append(f"{slug}: too small ({im.width}x{im.height})")
                continue
            im.thumbnail((1200, 900))
            (IMG / "web").mkdir(parents=True, exist_ok=True)
            im.save(IMG / item["file"], "WEBP", quality=84, method=6)
    except (OSError, UnidentifiedImageError) as exc:
        invalid.append(f"{slug}: {exc}")
        continue
    digest = hashlib.sha256(raw.read_bytes()).hexdigest()
    duplicates.setdefault(digest, []).append(slug)
    if not item.get("source") or not item.get("licence"):
        unsourced.append(slug)
    if item.get("reviewed") is not True:
        unreviewed.append(slug)
    for dish_id in item.get("dish_ids", []):
        if dish_id in seen_ids:
            invalid.append(f"duplicate dish mapping: {dish_id}")
        seen_ids[dish_id] = slug

dup_groups = [v for v in duplicates.values() if len(v) > 1]
print(f"concepts={len(items)} | mapped_dish_ids={len(seen_ids)}")
print(f"missing={len(missing)} | invalid={len(invalid)} | missing_source_or_terms={len(unsourced)} | unreviewed={len(unreviewed)} | duplicate_files={len(dup_groups)}")
for label, values in [("MISSING", missing), ("INVALID", invalid), ("UNSOURCED", unsourced), ("UNREVIEWED", unreviewed), ("DUPLICATES", dup_groups)]:
    if values: print(f"{label}: {values}")
complete = not (missing or invalid or unsourced or unreviewed or dup_groups)
print("COMPLETE" if complete else "NOT COMPLETE")
sys.exit(0 if complete else 1)
