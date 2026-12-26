# Twiggy Image System & Production Workflow

**Status at Phase 2 Freeze:** Prepared workflow (`docs/reference/twiggy_images_prepared/`) — **0 completed food photographs exist yet**. No photo files are assumed present.

---

## 1. Authoritative Contract (`images/manifest.json`)

- **46 base dish concepts** (`aloo-paratha` … `veg-thali-coastal`) map cleanly to all **3,000 dataset dish IDs** (`D0001`–`D3000`).
- Size/presentation variants (`Plain`, `Combo`, `Large`, `Regular`, `Special`) share their base concept's `image_url` (`/images/web/<slug>.webp`).
- Backend serializers expose `image_url` and `image_alt` (`"Illustrative photo of <Concept>"`) from the manifest across `search`, `menu`, `cart`, `preview`, `orders`, `suggestions`, and `Genie cards`. Frontend components never assemble image URLs from dish names directly.

---

## 2. Prompt Reconciliation Rule (Section 11.2.3)

- **Superseded:** `docs/reference/loose/IMAGE_PROMPTS (1).md` (and earlier `IMAGE_PROMPTS (2).md`) appended allergen-derived negative clauses such as `"Do not show: peanuts, cashews, cream..."`.
- **Authoritative Prompts:** `docs/reference/twiggy_images_prepared/images/PROMPTS.md` removes allergen-derived visual rules because dataset allergen lists are not complete ingredient lists and images are never safety evidence.
- **Visual Consistency:** Landscape 4:3, >=600×450 (`images/raw/<slug>.png|jpg`), single serving on neutral ceramic plate/bowl, warm light-stone surface, 45° angle, soft daylight, no text/logos/hands/collages.

---

## 3. Production & Validation Workflow (Phase 9)

1. Verify manifest maps `3,000/3,000` unique `dish_id`s across `46/46` concepts.
2. Obtain owner approval on image generation source/account & cost (e.g., Antigravity `image-generator` or Gemini image model / licensed stock).
3. Generate/source 46 individual assets into `images/raw/<slug>.png|jpg`; record exact `source`, `generator/model/version` or `licence/terms` in `images/manifest.json` with `reviewed: false`.
4. Present 46-image contact sheet (+ full-res assets) for owner manual review; mark `reviewed: true` only after approval and log any exceptions.
5. Upgrade & run `scripts/check_images.py` (with Pillow) to assert:
   - `46/46` raw files exist, non-corrupt, `>=600×450`, 0 binary duplicates,
   - `3,000/3,000` dish IDs mapped exactly once,
   - `source` & `licence/terms` non-empty, `reviewed == True`,
   - WebP derivatives (`<=1200×900`, quality `84`) written to `images/web/<slug>.webp` and committed as persistent static assets.
6. Document final counts and exceptions in `docs/IMAGE_COVERAGE_REPORT.md` and verify live production image URLs on desktop & mobile.
