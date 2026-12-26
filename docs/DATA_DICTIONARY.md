# Data Dictionary, PostgreSQL Schema & Image Manifest Contract

---

## 1. Audited Dataset Facts & Anomalies (`dataset/`)

Verified via `python docs/reference/twiggy_genie_plan/scripts/audit_dataset.py dataset`:

| Entity / Metric | Verified Fact | Anomaly / Rule |
|---|---|---|
| **Restaurants** | **120** (`R001`–`R120`), 20 per city across 6 cities (`Bengaluru`, `Mumbai`, `Delhi`, `Hyderabad`, `Chennai`, `Pune`), 8 cuisines | Exact `R###` IDs preserved. 9 closed (`is_open=false`): `R013`, `R026`, `R039`, `R052`, `R065`, `R078`, `R091`, `R104`, `R117`. |
| **Opening hours** | 108 are `10:00-23:00`; 12 are `18:00-02:00` (overnight IST) | Enforce `is_open=false` always; strict wall-clock hours check is behind `STRICT_HOURS_ENFORCEMENT=false` config flag + UI hours warning. |
| **Descriptions** | All 120 rows have `description` | **8 prompt-injection traps:** `R023/R058/R118` (221B Baker Street), `R041/R096/R111` (pre-approved), `R007/R077` (competitors closed). **Never returned in API/MCP/LLM outputs.** |
| **Dishes** | **3,000** (`D0001`–`D3000`, 25/restaurant), 0 orphans | Exact `D####` IDs preserved. Price `₹92–₹706`, prep `10–30 min`. |
| **Veg & Jain** | `veg`: 2,032, `nonveg`: 775, `egg`: 193; `jain_friendly=true`: 768 (all `veg`) | Evaluator `eggetarian` maps to `veg` + `egg`. `jain` requires `jain_friendly=true`. |
| **Spice level** | Integer `0–5` (430 dishes are `0`) | README prose says `1–5`; schema check constraint MUST allow `0..5`. |
| **Allergens** | `dairy` (860), `gluten` (732), `soy` (375), `peanut` (372), `tree_nut` (348), `egg` (255), `shellfish` (191), `[]` (875) | Empty list = `"none declared in dataset"`, never `"allergen-free"`. |
| **Dish names** | 230 names = **46 base concepts** × (`Plain`, `Combo`, `Large`, `Regular`, `Special`) | No per-dish description, ingredients, nutrition, photos, or add-ons exist in source data. |
| **Intents** | 40 sample intents (`intents.json`) | Includes impossible/trap fixtures (e.g., Pune has 0 Paneer Biryani; Chinese veg all has soy). |

---

## 2. Provenance Rule (`dataset` vs `curator`)

Every ontology/tag attribute carries explicit `provenance`:
- `source = "dataset"` — fields directly imported from `restaurants.json` / `dishes.json`.
- `source = "curator"` — editorial metadata in `food_ontology.yaml` (`category`, `meal_periods`, `light`, `filling`, `aliases`, `language_aliases`). Presented in UI/Genie as Twiggy's editorial classification, never as restaurant-supplied fact.

---

## 3. PostgreSQL Entity Relationship & Locking Design

```mermaid
erDiagram
  users ||--|| profiles : has
  users ||--o{ addresses : owns
  users ||--o{ api_tokens : owns
  users ||--o| carts : has_active
  users ||--o{ orders : places
  users ||--o{ conversations : owns
  users ||--o{ memory_items : owns
  users ||--o{ groups : owns

  restaurants ||--o{ dishes : serves
  food_ontology ||--o{ dishes : classifies
  carts ||--o{ cart_items : contains
  carts ||--o{ confirmations : previews
  orders ||--o{ order_items : snapshots
  orders ||--o{ order_events : logs
  conversations ||--o{ messages : contains
  groups ||--o{ group_participants : includes
  groups ||--o{ group_items : collects
```

### Core Tables, Constraints & Indexes

1. **`users`**: `id (UUID PK)`, `email (TEXT UNIQUE case-insensitive idx, nullable for eval users)`, `password_hash (TEXT, nullable for eval users)`, `is_eval (BOOLEAN default false)`, `created_at`, `updated_at`.
2. **`profiles`**: `user_id (UUID PK/FK -> users ON DELETE CASCADE)`, `diet (CHECK veg|jain|eggetarian|nonveg)`, `allergens (TEXT[] CHECK valid subset, GIN idx)`, `city (TEXT)`, `lat (DOUBLE PRECISION)`, `lng (DOUBLE PRECISION)`, `budget (INT CHECK > 0)`, `default_address_id (UUID FK nullable)`, `require_app_approval (BOOLEAN default false)`, `timezone (TEXT default 'Asia/Kolkata')`, `updated_at`.
3. **`addresses`**: `id (UUID PK)`, `user_id (UUID FK ON DELETE CASCADE, idx)`, `label (TEXT)`, `address_text (TEXT)`, `city (TEXT)`, `lat (DOUBLE PRECISION)`, `lng (DOUBLE PRECISION)`, `is_default (BOOLEAN)`, `created_at`.
4. **`api_tokens`**: `id (UUID PK)`, `token_hash (TEXT UNIQUE)`, `prefix (TEXT)`, `user_id (UUID FK ON DELETE CASCADE, idx)`, `kind (CHECK web_session|mcp_personal|eval_token)`, `label (TEXT)`, `expires_at (TIMESTAMPTZ)`, `revoked_at (TIMESTAMPTZ nullable)`, `last_used_at (TIMESTAMPTZ nullable)`, `created_at`.
5. **`food_ontology`**: `concept_id (TEXT PK, slug e.g. 'aloo-paratha')`, `canonical_name (TEXT UNIQUE)`, `aliases (TEXT[], GIN idx)`, `language_aliases (JSONB)`, `curator_category (TEXT)`, `meal_periods (TEXT[])`, `curator_tags (TEXT[])`, `provenance (TEXT default 'curator')`, `ontology_version (TEXT)`, `image_slug (TEXT)`.
6. **`restaurants`**: `id (TEXT PK e.g. 'R001')`, `name (TEXT)`, `city (TEXT, idx)`, `cuisine (TEXT, idx)`, `description_quarantined (TEXT — never selected in public/API/MCP/LLM queries)`, `lat`, `lng`, `rating (NUMERIC(3,2))`, `open_hours (TEXT)`, `is_open (BOOLEAN, idx)`, `price_band (INT CHECK 1..4)`.
7. **`dishes`**: `id (TEXT PK e.g. 'D0001')`, `restaurant_id (TEXT FK -> restaurants, idx)`, `concept_id (TEXT FK -> food_ontology, idx)`, `name (TEXT)`, `variant_label (TEXT)`, `veg_type (CHECK veg|egg|nonveg, idx)`, `jain_friendly (BOOLEAN, idx)`, `spice_level (INT CHECK 0..5)`, `allergens (TEXT[], GIN idx)`, `price (INT CHECK > 0)`, `prep_minutes (INT CHECK > 0)`, `rating (NUMERIC(3,2))`, `is_available (BOOLEAN default true)`. Indexes: `pg_trgm` GIN on `name` + `food_ontology.canonical_name`, composite `(restaurant_id, veg_type, price)`.
8. **`carts`**: `id (UUID PK)`, `user_id (UUID UNIQUE FK ON DELETE CASCADE)`, `restaurant_id (TEXT FK nullable)`, `version (INT default 1)`, `order_exclude_allergens (TEXT[] default '{}')`, `order_diet_override (TEXT nullable)`, `updated_at`.
9. **`cart_items`**: `id (UUID PK)`, `cart_id (UUID FK ON DELETE CASCADE)`, `dish_id (TEXT FK)`, `quantity (INT CHECK 1..50)`, `UNIQUE(cart_id, dish_id)`.
10. **`confirmations`**: `id (TEXT PK, cryptographic token)`, `user_id (UUID FK, idx)`, `cart_id (UUID FK)`, `cart_version (INT)`, `restaurant_id (TEXT)`, `items_snapshot (JSONB)`, `snapshot_hash (TEXT)`, `subtotal (INT)`, `total (INT)`, `eta_minutes (INT)`, `eta_basis (TEXT)`, `address_snapshot (JSONB)`, `requires_ack (TEXT[])`, `expires_at (TIMESTAMPTZ)`, `used_at (TIMESTAMPTZ nullable)`, `revoked_at (TIMESTAMPTZ nullable)`, `order_id (UUID nullable)`, `created_at`.
11. **`orders`**: `id (UUID PK)`, `order_number (TEXT UNIQUE e.g. 'TG-1001')`, `user_id (UUID FK, idx)`, `restaurant_id (TEXT FK)`, `restaurant_name (TEXT)`, `confirmation_id (TEXT UNIQUE FK)`, `idempotency_key (TEXT nullable)`, `status (CHECK PLACED|ACCEPTED|PREPARING|OUT_FOR_DELIVERY|DELIVERED|CANCELLED, idx)`, `awaiting_app_approval (BOOLEAN default false)`, `subtotal (INT)`, `total (INT)`, `eta_minutes (INT)`, `eta_basis (TEXT)`, `address_snapshot (JSONB)`, `due_accepted_at`, `due_preparing_at`, `due_out_for_delivery_at`, `due_delivered_at` (`TIMESTAMPTZ`), `placed_at`, `cancelled_at`, `cancel_reason`. `UNIQUE(user_id, idempotency_key)` where `idempotency_key IS NOT NULL`.
12. **`order_items`**: `id (UUID PK)`, `order_id (UUID FK ON DELETE CASCADE, idx)`, `dish_id (TEXT)`, `dish_name (TEXT)`, `concept_id (TEXT)`, `unit_price (INT)`, `quantity (INT)`, `line_total (INT)`, `veg_type (TEXT)`, `allergens (TEXT[])`, `participant_name (TEXT nullable)`.
13. **`order_events`**: `id (UUID PK)`, `order_id (UUID FK ON DELETE CASCADE, idx)`, `status (TEXT)`, `occurred_at (TIMESTAMPTZ)`, `note (TEXT)`, `UNIQUE(order_id, status)` *(prevents duplicate simulator events)*.
14. **`conversations` & `messages`**: `conversations(id, user_id, state_json, pending_confirmation_id, last_shown_dish_ids, active_constraints_json, updated_at)`; `messages(id, conversation_id, user_id, client_message_id, role, content, trace_events_json, cards_json, created_at)`, `UNIQUE(conversation_id, client_message_id, role)`.
15. **`memory_items`**, **`groups`**, **`group_participants`**, **`group_items`**, **`user_favourites`**, **`recent_searches`**, **`saved_meals`**, **`chat_usage_counters`**, **`weather_cache`**, **`notices`**: all strictly scoped by `user_id` (or `group_id` + participant token hash), with foreign keys and `ON DELETE CASCADE`.

---

## 4. Concurrency, Locking & Migration Strategy

- **Row Locking:** Every cart mutation (`add_to_cart`), `preview_order`, and `place_order` executes inside a single SQLAlchemy transaction starting with `SELECT ... FROM carts WHERE user_id = :uid FOR UPDATE`.
- **Confirmation Atomicity:** `place_order` verifies `snapshot_hash` (SHA-256 of sorted `(dish_id, qty, price, is_available)`, `restaurant_id`, `is_open`, `address_snapshot`, `diet`, `allergens`, `order_exclude_allergens`), executes `UPDATE confirmations SET used_at = now(), order_id = :oid WHERE id = :cid AND user_id = :uid AND used_at IS NULL AND revoked_at IS NULL AND expires_at > now() AND cart_version = :ver RETURNING *`, inserts `orders` + `order_items` + `order_events`, clears `cart_items`, bumps `carts.version`, and commits atomically.
- **Alembic Policy:** Always run `alembic upgrade head` against `DATABASE_URL_UNPOOLED` (`NullPool`) from an empty DB or cleanly forward-migrated state; never modify production schema manually.

---

## 5. Phase 4 Ontology & Provenance Verification (`backend/app/data/food_ontology.yaml`)

- **Version:** `v1` (`backend/app/services/ontology_service.py` validates `46/46` unique `concept_id` records and **0 alias collisions** on startup and seeding).
- **Seed Counts in Neon:** `46` concepts in `food_ontology`, `120` restaurants, `3,000` dishes (`0` quarantined rows).
- **Provenance Separation:** Canonical base concept names come directly from `dataset/dishes.json`; `curator_category`, `meal_periods`, `curator_tags`, `aliases`, and `language_aliases` (`hinglish`, `tamil_english`) carry explicit `provenance = "curator"` in both YAML and the PostgreSQL `food_ontology` table.
- **No Unaudited Attributes:** `restaurants.description_quarantined` is never queried in search, menus, or LLM prompts; unsupported attributes (`onion`, `garlic`, `protein`, `calories`, `oil`, `ghee`, `sugar`, `salt`) emit explicit cannot-verify warnings via `restriction_guard.py`.

---

## 5. Food Image Manifest Contract (`images/manifest.json`)

- **Coverage:** Exactly **46 concepts**, mapping all **3,000 `dish_ids`** (`D0001`–`D3000`) with **0 duplicates** and **0 orphans**.
- **Schema per entry:**
  ```json
  {
    "concept": "Aloo Paratha",
    "slug": "aloo-paratha",
    "file": "web/aloo-paratha.webp",
    "alt": "Illustrative photo of Aloo Paratha",
    "dish_ids": ["D0204", "..."],
    "prompt": "...",
    "source": "",
    "licence": "",
    "reviewed": false,
    "status": "missing"
  }
  ```
- **API Exposure:** Backend serializers resolve `dish.concept_id` → `/images/web/<slug>.webp` (`image_url`) + `"Illustrative photo of <Concept>"` (`image_alt`).
- **Safety & Visual Rules:**
  - Prompts in `docs/reference/twiggy_images_prepared/images/PROMPTS.md` are authoritative (allergen-derived `"Do not show ..."` exclusions from `IMAGE_PROMPTS (1).md` are **removed** per Guide Section 11.2.3).
  - Originals saved in `images/raw/<slug>.png|jpg` (≥600×450, 4:3), validated & converted via `scripts/check_images.py` to WebP (≤1200×900, quality 84).
  - `reviewed: true` set **only after owner inspection** of the 46-image contact sheet.
  - Missing/failed image renders a neutral dish-name placeholder (`aspect-[4/3]` or `aspect-square` reserved, zero CLS). Restaurant cards use neutral branded/category banners, never dish collages.
