# Twiggy Genie — Image Coverage & Verification Report (Phase 9)

**Current Status:** `NOT COMPLETE` (`0 / 46` concept image files generated)  
**Blocking Reason (Verified):** Antigravity's built-in `image-generator` subagent returned `503 Service Unavailable (MODEL_CAPACITY_EXHAUSTED): No capacity available for model gemini-nano-banana-3 on the server` across both Wave 1 (12 parallel invocations) and a single sequential test (`masala-dosa`). Per owner decision, external billing on the user's Gemini API keys was not used, and the pipeline is held cleanly for retrying Antigravity `image-generator` once capacity returns.

---

## 1. Verified Manifest & Prompt Audit (`Steps 1–3`)

- **Manifest integrity** ([images/manifest.json](file:///C:/Users/Shakthi%20Vyas/OneDrive/Desktop/TWIGGY/images/manifest.json)):
  - Base concepts: **46**
  - Dish mappings: **3,000 / 3,000** unique `dataset/dishes.json` IDs (`exact_match: True`, zero duplicates)
- **Prompt inconsistency resolution (`Step 3`)**:
  - Earlier draft prompts in [docs/reference/loose/IMAGE_PROMPTS (1).md](file:///C:/Users/Shakthi%20Vyas/OneDrive/Desktop/TWIGGY/docs/reference/loose/IMAGE_PROMPTS%20(1).md) erroneously excluded culinary ingredients based on dataset allergen labels (for example, telling Butter Chicken or Dabeli prompts not to depict nuts/dairy/etc. strictly from allergen tags).
  - Canonical prompts in [images/PROMPTS.md](file:///C:/Users/Shakthi%20Vyas/OneDrive/Desktop/TWIGGY/images/PROMPTS.md) and [images/manifest.json](file:///C:/Users/Shakthi%20Vyas/OneDrive/Desktop/TWIGGY/images/manifest.json) resolve this: all 46 prompts depict recognizable illustrative dish servings with uniform neutral ceramic plating, warm light-stone tabletop, 45° angle, natural window light, landscape `4:3`, and explicit illustrative disclaimer.
- **API & UI Wiring**:
  - Backend APIs (`/api/search`, `/api/restaurants/{id}/menu`, `/api/cart`, `/api/cart/preview`, `/mcp` dish tools) emit `/images/web/<image_slug>.webp` and `image_alt` across all 46 concepts.
  - Shared UI primitive `DishImage` ([Primitives.tsx](file:///C:/Users/Shakthi%20Vyas/OneDrive/Desktop/TWIGGY/frontend/src/components/ui/Primitives.tsx)) provides reserved `4:3` / `1:1` aspect ratio, `srcSet` (`-480w.webp` + `1200w`), lazy loading, `decoding="async"`, `alt` text, and safe fallback monogram placeholder when photos are absent.
  - [main.py](file:///C:/Users/Shakthi%20Vyas/OneDrive/Desktop/TWIGGY/backend/app/main.py) mounts `frontend/public/images` at `/images`.

---

## 2. Pipeline Validation (`scripts/check_images.py`)

`python scripts/check_images.py` validates:
- Minimum dimensions (`>= 600x450`) and `4:3` landscape aspect ratio (`1.15 <= w/h <= 1.55`)
- Zero corrupt files & zero duplicate SHA-256 raw hashes across slugs
- Exact `46` concepts and `3,000/3,000` unique `dataset/dishes.json` IDs
- Non-empty `source`, `licence`, and manual `reviewed: true` flags in `images/manifest.json`
- Outputs optimized `.webp` (`1200x900` max) and `-480w.webp` (`480x360`) derivatives into `images/web/` and `frontend/public/images/web/`, plus an optional `--contact-sheet <path.png>` montage for human review.

Latest observed run:
```text
concepts=46 | mapped_dish_ids=3000 | raw_present=0
missing=46 | invalid=0 | missing_source_or_terms=0 | unreviewed=0 | duplicate_files=0
NOT COMPLETE
```

---

## 3. Exact Next Steps When `image-generator` Capacity Returns

1. Generate all 46 raw PNGs into `images/raw/<slug>.png` using the prompts in `images/PROMPTS.md`.
2. Record `source`, `licence`, and `reviewed: false` in `images/manifest.json`.
3. Run:
   ```powershell
   python scripts/check_images.py --allow-unreviewed --contact-sheet images/contact_sheet.png
   ```
4. Owner inspects the 46-tile contact sheet and full-size raw photos, logs any exceptions, and flips `reviewed: true` for approved entries.
5. Re-run `python scripts/check_images.py` (must print `COMPLETE`, exit `0`), rebuild `cd frontend && npm run build`, and re-run Playwright visual verification on live cards.
