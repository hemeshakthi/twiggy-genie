# Twiggy Genie — Image Coverage & Verification Report (Phase 9)

**Sourced Assets:** **46 / 46** distinct real food photographs physically present in [images/raw/](file:///C:/Users/Shakthi%20Vyas/OneDrive/Desktop/TWIGGY/images/raw) (`0` missing, `0` invalid, `0` duplicate SHA-256 hashes, `0` missing source/licence).  
**Validation Gate Status:** `NOT COMPLETE` solely because `reviewed: false` (`unreviewed=46`) awaits final owner approval of the 46-tile contact sheet per Phase 9 Step 7.

---

## 1. Source, Attribution & Licence Audit (`46 / 46`)

- **Source:** Wikimedia Commons (`CC0`, `Public domain`, `CC BY 2.0/3.0/4.0`, `CC BY-SA 2.0/3.0/4.0`). All `NC`/`ND`/watermarked/collage/vendor-crowd hits rejected; 11 initial misses/mismatches visually caught on contact sheet and replaced with clean dish photographs.
- **Manifest integrity** ([images/manifest.json](file:///C:/Users/Shakthi%20Vyas/OneDrive/Desktop/TWIGGY/images/manifest.json)):
  - Base concepts: **46**
  - Dish mappings: **3,000 / 3,000** unique `dataset/dishes.json` IDs (`exact_match: True`, `0` duplicates)
  - Attribution/source fields populated: **46 / 46** (`missing_source_or_terms=0`)
- **Physical Derivatives Generated**:
  - `images/raw/`: **46** individual originals (`4:3` landscape, `>= 600x450`, JPEG/PNG, distinct SHA-256 hashes)
  - `images/web/`: **92** `.webp` files (`46` full `<=1200x900` + `46` responsive `-480w.webp`)
  - `frontend/public/images/web/`: **92** `.webp` files (`46` full + `46` `-480w.webp`) synced cleanly for Vite static build & FastAPI `/images` serving.

---

## 2. Observed Validation & Live Verification Output

- **`python scripts/check_images.py --allow-unreviewed`**:
  ```text
  concepts=46 | mapped_dish_ids=3000 | raw_present=46
  missing=0 | invalid=0 | missing_source_or_terms=0 | unreviewed=46 | duplicate_files=0
  COMPLETE
  ```
- **`python scripts/check_images.py`** (strict human-review check):
  ```text
  concepts=46 | mapped_dish_ids=3000 | raw_present=46
  missing=0 | invalid=0 | missing_source_or_terms=0 | unreviewed=46 | duplicate_files=0
  NOT COMPLETE
  ```
- **`cd frontend && npm run build`**: Exited `0` (`3.77s`).
- **`node frontend/tests/e2e.mjs`** (live Chromium against `http://127.0.0.1:8018`): **ALL PLAYWRIGHT E2E + AXE-CORE + RESPONSIVE CHECKS PASSED**; live Search screenshot (`03-search-desktop.png`) visually verified rendering real dish photographs cleanly across cards.

---

## 3. Final Owner Sign-Off Step

Once you approve the visually verified 46-tile contact sheet, set `"reviewed": true` across [images/manifest.json](file:///C:/Users/Shakthi%20Vyas/OneDrive/Desktop/TWIGGY/images/manifest.json) and re-run `python scripts/check_images.py` (which will then print `COMPLETE` with exit code `0`).
