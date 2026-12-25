# Twiggy Genie food-image asset pack

## Current status
This pack is prepared, **not image-complete**. It maps 3,000 dish records to 46 base dish concepts. It contains prompts, a manifest, and validation tooling. `images/raw/` is intentionally empty until individual images are generated or licensed and added.

## Workflow
1. Generate or license one separate 4:3 image for each slug in `images/PROMPTS.md`.
2. Save originals in `images/raw/<slug>.png` (or `.jpg`).
3. Review each image manually for correct dish identity, visual quality, and misleading/unwanted visible additions.
4. Add the actual source and licence/usage terms to that manifest entry. For generated images, record the generator/model and applicable terms; do not call it a third-party licence.
5. Set `reviewed: true` only after human review.
6. Install Pillow (`python -m pip install Pillow`) and run `python scripts/check_images.py`.
7. Integrate `images/web/<slug>.webp` through the backend's image manifest/API. Do not hardcode paths across frontend components.

## Dataset mapping
- 46 base concepts
- 3,000 dish records mapped to those concepts
- Variants reuse their base-concept image; do not generate a separate image for every size/variant.

## UI placement
Home recommendations, search results, restaurant menus, dish detail, Genie recommendation cards, cart, checkout preview, order history. Use 4:3 cards and square crops for compact thumbnails. Reserve image dimensions to prevent layout shift and lazy-load below the fold.

## Truth and safety
- Images are illustrative, not restaurant-specific photographs.
- Images do not establish ingredients, allergen status, dietary suitability, portion size, or availability.
- Keep allergen/diet decisions based on authoritative dataset fields and backend policy, never visual inference.
- If an image is missing or fails to load, show a neutral dish-name placeholder.
- Do not use a restaurant dish collage as though it were a photograph of that restaurant.

## Completion definition
Do not call this complete until all 46 images exist, are valid, have source/generation metadata, have been reviewed, and all 3,000 dish IDs resolve to exactly one manifest entry. The checker reports `COMPLETE` only when required checks pass.
