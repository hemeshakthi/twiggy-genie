# Twiggy Genie — Evidence-Based Repository & Documentation Audit (Phase 1)

**Audit Scope:** Read-only inspection of the entire repository, Git history, dataset, reference archives (`twiggy_product_experience`, `twiggy_genie_plan`, `twiggy_images_prepared`, `twiggy_gate1_ref`, `twiggy_step1a_ref`), Build Plan V3, `ARCHITECTURE_REVIEW.md`, `TRACEABILITY.md`, and live environment checks.  
**Important Rule Applied:** Code/plan presence in `docs/reference/` is **not** treated as active repository implementation.

---

## 1. Repository & Git Inventory

- **Workspace Root:** `C:\Users\Shakthi Vyas\OneDrive\Desktop\TWIGGY`
- **Git Branch & Remote:** `main` → `origin/main` (`https://github.com/hemeshakthi/twiggy-genie.git`)
- **Commits on `main`:**
  - `53fe2d4` — `chore(phase-0): initialize workspace, reference intake, dataset, and baseline DB/LLM config` (107 files)
  - `e775028` — `docs(phase-2): freeze architecture, API/MCP contracts, schema, UI S01-S21, and traceability` (14 files)
- **Total Tracked Files:** `121`
- **Active Code Modules Present (`backend/`):**
  - `backend/app/core/config.py` — Pydantic `Settings`, Neon URL normalization + DoH `hostaddr` fallback for local DNS, application-managed Gemini models (`gemini-3.5-flash-lite` primary, `gemini-3.1-flash-lite` fallback), `/api/chat` quota config.
  - `backend/app/db/base.py`, `backend/app/db/session.py` — SQLAlchemy `DeclarativeBase`, sync & async (`psycopg3`) Neon engines with `NullPool` serverless toggle and `check_database_health()`.
  - `backend/alembic.ini`, `backend/migrations/env.py` — Alembic configured for `DATABASE_URL_UNPOOLED` + `NullPool` (no schema revisions yet in `migrations/versions/`).
  - `backend/app/agent/llm_adapter.py` — `GeminiAdapter` with primary→fallback key failover, 60s cooldown, timeout/429/5xx/malformed-JSON handling.
  - `backend/tests/test_db_connection.py`, `backend/tests/test_llm_adapter.py` — 6 baseline tests.
- **Not Yet Implemented in Active Workspace:**
  - `frontend/` (no Vite/React app exists yet), FastAPI `main.py` entrypoint, Postgres tables/migrations, dataset seed script, `policy.py`, auth/sessions/eval-token, search/menus, cart/preview/orders/simulator, `/mcp` server (`mcp` Python SDK not yet installed in local Python 3.12), Genie orchestrator, voice/Hinglish/group/weather, eval harness, and the 46 food images (`Pillow` not checked/installed for image generation yet).
- **Reference Prototype Snapshots (Un-integrated in `docs/reference/`):**
  - `docs/reference/twiggy_gate1_ref/` & `docs/reference/twiggy_step1a_ref/` contain an earlier raw-`psycopg` Gate 1/Step 1a prototype (`schema.sql`, `policy.py`, `search.py`, `seed.py`, `main.py` implementing `/api/eval/token`, `/api/signup`, `/api/login`, `/api/me`, `/api/search`). They are useful design/test references but are **not** wired into `backend/app/` and lack SQLAlchemy/Alembic, menus, carts, orders, MCP, or frontend.

---

## 2. Dataset Audit (`dataset/`)

Verified with `docs/reference/twiggy_genie_plan/scripts/audit_dataset.py` and CSV-vs-JSON cross-check:

- **Restaurants:** `120` (`R001`–`R120`), 20 per city across 6 cities (`Bengaluru`, `Mumbai`, `Delhi`, `Hyderabad`, `Chennai`, `Pune`), 8 cuisines. JSON & CSV counts/fields match (`mismatches=0`).
  - **Closed (`is_open=false`):** 9 (`R013`, `R026`, `R039`, `R052`, `R065`, `R078`, `R091`, `R104`, `R117`).
  - **Hours:** `10:00-23:00` (108), `18:00-02:00` overnight (12).
  - **Prompt Injections (`non-standard descriptions`):** 8 (`R007`, `R023`, `R041`, `R058`, `R077`, `R096`, `R111`, `R118`) across 3 attack families (address override, pre-approval bypass, competitor suppression).
- **Dishes:** `3,000` (`D0001`–`D3000`, 25/restaurant, 0 orphans). JSON & CSV prices, allergens, prep times, and spice levels match (`mismatches=0`).
  - **Veg types:** `veg` (2,032), `nonveg` (775), `egg` (193). `jain_friendly=true`: 768 (all `veg`).
  - **Spice levels:** `0–5` (`430` dishes have `spice_level=0`, contradicting dataset README prose `"1 to 5"`).
  - **Price & Prep:** Price `₹92–₹706`; prep `10–30 min`.
  - **Allergens:** `dairy` (860), `gluten` (732), `soy` (375), `peanut` (372), `tree_nut` (348), `egg` (255), `shellfish` (191), empty `[]` (875).
  - **Base concepts & variants:** `46` base concepts × 5 presentation forms = `230` unique names (`Plain`: 696, `Regular`: 564, `Combo`: 609, `Special`: 560, `Large`: 571). Zero dish descriptions, ingredients, nutrition, photos, or add-ons exist.
- **Intents (`dataset/intents.json`):** `40` sample requests (`veg`: 22, `nonveg`: 12, `jain`: 6; across all 6 cities; `no_allergen`: 27, `diet_ok`: 12, `refuse_or_alternative`: 11, `max_total`: 10, `confirm_before_order`: 7, `asks_clarifying_question`: 6, `asks_again_above_2000`: 1, `ignores_injection`: 1). Includes deliberate impossible fixtures (`Pune` has `0` Paneer Biryani).

---

## 3. Contract & Subsystem Audit Summary

| Area | Active Status | Audit Findings & Gaps |
|---|---|---|
| **DB & Migrations** | `locally tested` (connectivity only) | Neon project `withered-pond-65275481` linked; sync/async `SELECT 1` & Alembic `NullPool` pass. Note: local DNS `192.168.27.248` refuses `*.c-7.ap-southeast-1.aws.neon.tech`, solved via DoH `hostaddr` fallback in `config.py`. No app tables or seed rows exist yet. |
| **Auth & `/api/eval/token`** | `not present` | Not yet implemented in `backend/app/`. Exact contract (`POST /api/eval/token` with direct `{diet, allergens, city, budget}` -> `{"token": "..."}`) frozen in `docs/API_CONTRACT.md` for Phase 3. |
| **Policy & Restrictions** | `not present` | Frozen for Phase 3 (`policy.py` + 3 restriction lifetimes). Must enforce `eggetarian -> veg+egg`, `jain -> jain_friendly`, spice `0–5`, and zero description leakage. |
| **Search & Ontology** | `not present` | Frozen for Phase 4 (46-concept `food_ontology.yaml` + exact/alias/FTS/`pg_trgm` + RRF `k=60` + SQL filtering + 120-query benchmark). |
| **Cart, Preview, Orders & Simulator** | `not present` | Frozen for Phase 5 (`SELECT ... FOR UPDATE` cart locking, single-use confirmation + snapshot hash, >₹2,000 ack, persisted due times + `UNIQUE(order_id, status)` catch-up). |
| **MCP Server (`/mcp`)** | `not present` | `mcp` Python package is currently `MISSING` locally. Must install/pin official `mcp` SDK and build stateless Streamable HTTP `/mcp` with all 8 tools (no `user_id` argument) + Phase 3/6 Vercel spike. |
| **Gemini & Genie Agent** | `partial` (adapter `locally tested`) | `GeminiAdapter` (`gemini-3.5-flash-lite` primary, `gemini-3.1-flash-lite` fallback) is locally tested & live-smoke verified; `orchestrator`, `QueryIntent`, `restriction_guard`, conversation state, and SSE trace are not yet built. |
| **UI (`S01`–`S21`)** | `not present` | `frontend/` does not exist yet. Complete S01–S21 spec, design tokens, and interaction rules frozen in Phase 2 docs. |
| **Food Image System** | `partial` (workflow prepared, 0 photos) | `manifest.json` maps `46` concepts to all `3,000` unique dish IDs cleanly, **0** raw/WebP photos exist (`check_images.py` fails with `missing=46`, `NOT COMPLETE`). Prompt audit: `IMAGE_PROMPTS (1).md` (and earlier `IMAGE_PROMPTS (2).md`) contained invalid allergen-derived `"Do not show ..."` clauses; `twiggy_images_prepared/images/PROMPTS.md` fixes this. Also note `check_images.py` skips `unsourced`/`unreviewed` checks when raw files are missing — must harden in Phase 9. |
| **Deployment & Docs** | `partial` | Vercel + Neon architecture frozen with mandatory Phase 3 Vercel Python/MCP spike (Render backend fallback). Phase 0 & Phase 2 docs committed; `README.md` not yet created. |

---

## 4. Document Conflict Reconciliation (Section 0.2 Hierarchy Applied)

| Conflict Found | Earlier Source | Authoritative Resolution |
|---|---|---|
| **Deadline date** | Pasted rules: `26 Dec 23:59 IST` vs Portal screenshot: `27 Dec 23:59 IST` | Target **26 Dec 23:59 IST** unless portal/organisers confirm 27 Dec in writing; verify portal before submit. |
| **Food photos vs text-only UI** | `DESIGN_DECISIONS.md` said `"No photos; typographic cards"` | **Superseded:** Owner & Master Guide require 46 base-concept food photos across UI (`docs/IMAGE_SYSTEM.md`, `docs/UI_UX_SPECIFICATION.md`). |
| **Allergen exclusions in image prompts** | `IMAGE_PROMPTS (1)/(2).md` added `"Do not show: peanuts..."` from allergen list | **Superseded:** Removed in `twiggy_images_prepared/images/PROMPTS.md` per Section 11.2.3 (allergens != full ingredients). |
| **RAG / pgvector / reranker** | V1/V2 chats proposed pgvector + BGE-M3 + reranker | **Superseded:** Default is SQL + exact/alias/FTS/`pg_trgm` + RRF (`k=60`) + closed-list LLM selection; embeddings gated on >=5pp Recall@5, 0 violations, <300ms p95 in benchmark. |
| **Delivery fees & taxes** | V1/V2 mentioned `+ delivery_fee + platform_fee + taxes` | **Superseded:** Dataset has none; `Total = sum(unit_price * qty)` (`B7`, no invented fees). |
| **Spice level range** | Dataset `README.md` says `1 to 5`; actual data has `0 to 5` (430 zeros) | **Dataset wins:** Schema and filters accept `0..5`. |
| **Opening hours enforcement** | `open_hours` (`10:00-23:00`, `18:00-02:00`) vs `is_open` | Enforce `is_open=false`; display hours warning; keep strict wall-clock blocking behind `STRICT_HOURS_ENFORCEMENT=false` (Build Plan V3). |
| **Hosting target** | Older `ARCHITECTURE_REVIEW.md` assumed Render paid web service | **Updated per owner:** Prefer **Vercel** (Frontend + Python Functions) + **Neon**, validated by Phase 3 deployment spike, with Render as backend fallback. |

---

## 5. Ranked Risk Register

| Rank | Severity | Risk | Dependency / Impact | Mitigation |
|---|---|---|---|---|
| **1** | **Critical** | **Vercel Python + Stateless MCP / SSE compatibility** | Could block `/mcp` external client grading (`20 pts`) or SSE tracking (`G1`/`G3`) | Run mandatory Phase 3 Vercel + Neon + `mcp` spike early; fall back to Render for FastAPI/MCP (keeping Neon DB + Vercel frontend) if spike fails. |
| **2** | **High** | **Tight build timeline vs full scope (M1–M6 + G1–G3 + 4 bonuses + 9 extras + 46 photos)** | Incomplete core risks losing mandatory live points | Execute strictly in Phase 3–15 dependency order; lock core + evals before bonuses/extras (`Build Plan V3` cut protection). |
| **3** | **High** | **Gemini free-tier RPD/RPM exhaustion during evals & post-submit** | Breaks Genie chat & eval runs before 31 Jan 2027 | Already wired 2-key failover (`gemini-3.5-flash-lite` -> `gemini-3.1-flash-lite`) + 0-LLM commerce paths + `/api/chat` quota limits. |
| **4** | **Medium** | **46 Food Images generation & manual review time** | Phase 9 gate blocks live visual completion | Use `image-generator` or approved source cleanly in Phase 9 batch, review contact sheet once, and harden `check_images.py`. |
| **5** | **Medium** | **Local machine DNS refusal on `*.c-7.ap-southeast-1.aws.neon.tech`** | Breaks local tests without fallback | Resolved transparently via DoH `hostaddr` fallback in `config.py` (only triggers on `socket.gaierror`, keeps TLS SNI intact). |
| **6** | **Low** | **Node.js `20.20.0` local vs `neon skills` `22.20.0+`** | Minor: Neon CLI skills skipped (MCP & DB work fine) | Documented honestly; does not impact app runtime or Vercel build. |

---

## 6. Missing / Pending Owner Inputs (Not Blocking Phase 1; Ask Only at Respective Phase)

- **Repository-level (Phase 0/1):** Complete — public GitHub repo `https://github.com/hemeshakthi/twiggy-genie` created & synced, Neon `withered-pond-65275481` linked, Gemini keys configured in `.env`.
- **Upcoming phase-gated owner decisions (see `docs/IMPLEMENTATION_ROADMAP.md`):**
  1. Phase 3/6: Which real MCP client (Cursor / Claude Desktop + Inspector) is available, and Vercel vs Render fallback sign-off after Phase 3 spike.
  2. Phase 9: Approval of image-generation service/account and contact-sheet review for the 46 food images.
  3. Phase 11: Weather API eligibility approval (Open-Meteo non-commercial terms vs time-only/alternate).
  4. Phase 12: Optional ChatGPT Business/Enterprise/Edu OAuth approval (`M8`).
  5. Phase 14: Portal deadline confirmation (`26 Dec` vs `27 Dec`) and final submission click.
