# Twiggy Genie

**Food ordering, reimagined for the AI era.**  
*One food commerce platform. Any AI assistant. One intelligent, safety-verified ordering experience.*

> **From intent to intelligent commerce:**  
> **Discover** → **Understand** → **Validate** → **Preview** → **Confirm** → **Fulfil**

**Live Application:** [https://twiggy-genie-blush-chi.vercel.app](https://twiggy-genie-blush-chi.vercel.app)  
**Remote MCP Endpoint:** `https://twiggy-genie-blush-chi.vercel.app/mcp`  
**Deep Engineering Specification:** [`ARCHITECTURE.md`](ARCHITECTURE.md)

---

## 1. The Product Story: Why Twiggy Genie Exists

Conventional food delivery applications force customers to translate a simple craving into dozens of taps: pick a city, toggle dietary chips, open restaurants one by one, scroll menus, watch out for hidden allergens, adjust cart quantities, recalculate delivery budgets, and repeat the whole routine if a group of friends joins. Even when an AI assistant sits on top of a catalogue, letting a language model freely guess ingredients, prices, or order placement breaks trust the moment an allergy or double-order happens.

**Twiggy Genie** turns food commerce upside down. Instead of making people navigate menus, users simply express what they want in plain English, Hinglish, Tamil-English, or spoken voice — either inside Genie's native web interface or from any Model Context Protocol (MCP) assistant. An intelligent agent handles **Discover** and **Understand**, while a deterministic commerce core owns **Validate**, **Preview**, **Confirm**, and **Fulfil** over a single Neon PostgreSQL database.

Every request flows through one continuous, auditable six-stage lifecycle:

1. **Discover** — Find open restaurants and eligible dishes matching what the user actually wants across 6 Indian cities and 46 dish concepts.
2. **Understand** — Parse natural language, conversational edits, quantities, spice preferences, budgets, time limits, and per-order exclusions.
3. **Validate** — Strictly enforce dietary tiers, allergens, open-restaurant status, and budget caps in server-side SQL and transaction code.
4. **Preview** — Lock the active cart, recalculate prices and delivery time from real restaurant coordinates, highlight cross-contact or budget notices, and mint a short-lived single-use confirmation token.
5. **Confirm** — Require explicit customer approval (plus a second confirmation step above ₹2,000 or over budget) before committing an order.
6. **Fulfil** — Place the order atomically, record immutable line-item snapshots, and stream simulated delivery lifecycle stages (`PLACED` → `ACCEPTED` → `PREPARING` → `OUT_FOR_DELIVERY` → `DELIVERED`) with safe cancellation and live reconnection.

---

## 2. Complete Product Capabilities

### Discovery, Commerce & Safety
1. **Authentication & Dietary Profiles:** Users register or log in with email and password (`scrypt` salted hashing, `HttpOnly` session cookie + cross-site protection), configure one of four dietary tiers (`veg`, `jain`, `eggetarian`, `nonveg`), select any of seven tracked allergens (`dairy`, `gluten`, `peanut`, `tree_nut`, `soy`, `egg`, `shellfish`), set a default order budget, manage multiple delivery addresses, and issue personal MCP bearer tokens.
2. **Restaurant Discovery:** Browse 120 restaurants across **Bengaluru, Chennai, Delhi, Hyderabad, Mumbai, and Pune** with city filtering, cuisine filtering, minimum rating, delivery-time caps, pure-vegetarian filtering, open-only toggles, and sorting by rating, estimated delivery time (ETA), price band, or name.
3. **Menu Exploration:** View complete restaurant menus with live per-dish eligibility badges (`allowed` vs explicit `blocked_reasons` such as `DIET_BLOCKED`, `ALLERGEN_BLOCKED:peanut`, `RESTAURANT_CLOSED`, or `DISH_UNAVAILABLE`), spice ratings (`0–5`), and honest cross-contact disclaimers.
4. **Intelligent Natural-Language Search:** Layered retrieval combining exact dish/concept matching, curated 46-concept culinary aliases, PostgreSQL full-text search, trigram fuzzy similarity (`pg_trgm`), Reciprocal Rank Fusion (`k=60`), and optional closed-list Gemini concept selection — always hard-filtered in SQL before ranking so unsafe dishes never appear.
5. **Conversational Multi-Turn Ordering:** Genie supports multi-turn context across messages, including quantity updates (`"make it two"`), in-cart dish swaps (`"swap the paneer for something less spicy"`), ordinal selection (`"add the first one"`, `"pehla wala"`), pausing (`"don't order yet"`), and single-question clarification when a request is vague or contradictory (`"something nice"`, `"jain chicken biryani"`).
6. **Three-Tier Dietary & Allergen Protection:** Saved profile rules set a strict floor that chat can tighten for a single meal (`"no peanuts this time"`) but never loosen (`"ignore my dairy allergy"` is refused). Dietary eligibility (`jain` ⊂ `veg` ⊂ `eggetarian` ⊂ `nonveg`) and all seven allergens are enforced identically in search, menus, carts, previews, orders, groups, and MCP tools.
7. **Budget-Aware Discovery:** Handles stated per-order ceilings (`"under ₹300"` / `"300 ke andar"`), asks for clarification when multi-person budget scope is ambiguous (`"3 meals, 300"`), warns when a cart exceeds the user's saved profile budget, and flags orders over **₹2,000** for a mandatory extra confirmation step.
8. **Single-Restaurant Cart Management:** Row-locked server-side shopping carts (`SELECT ... FOR UPDATE`) maintain one restaurant at a time, trigger an explicit replacement confirmation dialog on restaurant conflicts, support exact quantity adjustments (`set` / `add` / `0` to remove), and automatically invalidate stale checkout previews whenever items or restrictions change.
9. **Hash-Bound Order Previews & Atomic Confirmation:** Previewing validates every dish against live database prices and eligibility, computes a SHA-256 snapshot hash of the cart version, delivery coordinates, items, and dietary context, and issues a short-lived single-use `confirmation_id`. Order placement consumes that token atomically in Postgres, supports `idempotency_key` replay recovery, and prevents double-orders under concurrent clicks.
10. **Order Tracking & Safe Cancellation:** Every order stores persisted schedule timestamps for `ACCEPTED`, `PREPARING`, `OUT_FOR_DELIVERY`, and `DELIVERED` so idempotent catch-up progresses active orders even across serverless idle windows. Orders can be cancelled safely while in `PLACED` or `ACCEPTED` status and are blocked cleanly once kitchen preparation starts (`PREPARING` or later).
11. **External AI Interoperability via MCP:** Any MCP-compatible AI assistant (Claude Desktop, Cursor, MCP Inspector, or automated evaluators) connects to `/mcp` over stateless Streamable HTTP with a per-user bearer token and invokes the exact same commerce core through eight typed tools.

### Intelligence, Continuity & Experience Features
12. **Streaming Responses & Live Tool Traces:** Genie streams structured Server-Sent Events (`message_start`, `tool_start`, `tool_result` with correlated `trace_id` and `duration_ms`, `cards`, `preview`, `clarify`, `text_delta`, `done`) so users watch every search, menu check, cart edit, and preview as it executes.
13. **Preference Memory ("Your Usual"):** Once a user has at least three non-cancelled orders with matching items at a restaurant, Twiggy derives an inspectable `PreferenceMemory` summary with source order attribution, live price/open/dietary revalidation before adding to cart, and one-click delete or history reset controls.
14. **Favourites & Recent Searches:** Users can bookmark restaurants and dishes with live availability and dietary revalidation on reload, inspect recent search chips (auto-recorded on web searches), delete individual entries, or clear search history.
15. **Saved Meal Combinations:** Turn any active cart into a reusable named meal combo stored with real dish IDs and quantities. Reloading revalidates every item against current open status and dietary rules (blocking safely with `422` if profile allergies tightened, and prompting cleanly on `409` cart conflict).
16. **Restaurant Comparison:** Side-by-side comparison across two or more restaurants showing verified metrics only (city, cuisine, rating, price band, open status, hours, ETA, and eligible dish count).
17. **Persisted Activity Notices:** Automatically surfaces order lifecycle and group order events in a unified notification inbox with per-user persisted dismissal state and header unread counts.
18. **Optional In-App Final Approval Hold:** Security-conscious users can enable `require_app_approval` in Profile settings so confirmed orders hold in `PLACED` until explicitly approved inside the Twiggy web interface.
19. **Offline Write Protection & Static Web App Shell:** Includes a static `manifest.webmanifest`, theme metadata, and network-status awareness that surfaces a clear offline banner and disables cart/order mutations while offline so state cannot drift.
20. **Responsive Multi-Device Interface:** Verified with `@axe-core/playwright` (`0` severe accessibility violations) and zero horizontal overflow across desktop (`1280px`), tablet (`768px`), and mobile (`360px`) viewports.
21. **Food Photography & Honest Attribution:** Every dish across all 3,000 catalogue items maps deterministically through one of 46 curated, human-reviewed `4:3` WebP images (`images/manifest.json`) with illustrative captions and explicit notices reminding users that photos never guarantee allergen safety.

---

## 3. Four Signature Bonus Experiences

### 1. Multimodal Voice Ordering (`/genie`)
- **Push-to-Talk & Language Selection:** Users hold or toggle the microphone button using the Web Speech API across Indian English (`en-IN`), Hindi/Hinglish (`hi-IN`), or Tamil (`ta-IN`).
- **Editable Transcript Before Sending:** Spoken audio fills an editable transcript preview bar rather than firing blindly into a cart mutation, protecting against speech-recognition slips.
- **Voice Hesitation Guard & Readback Barge-In:** Ambiguous phrasing like `"yeah... no masala dosa"` triggers an immediate clarification prompt, while optional spoken readback (SpeechSynthesis) interrupts immediately whenever the user starts typing or taps the microphone again. Graceful fallback messages appear on browsers lacking SpeechRecognition.

### 2. Multilingual Conversational Hinglish & Tamil-English
- **Natural Hinglish Ordering:** Users can combine Hindi/English seamlessly — quantities (`ek`, `do`, `teen`, `paanch`), allergen negations (`"bina moongfali"`, `"dahi mat dalna"`, `"peanuts nahi chahiye"`), budgets (`"300 ke andar"`), spice preferences (`"kam mirchi"`, `"zyada teekha"`), and confirmations (`"haan"`, `"ruko"`, `"abhi nahi"`).
- **Reviewed Tamil-English Support:** Understands everyday phrases like `"rendu masala dosa verkadalai vendam 400 kulla"` (`vendam`/`illama`, `muttai`, `paal`, `thayir`, `kaaram`, `kulla`) and responds naturally in the user's detected conversational style while keeping identical SQL/policy guardrails.

### 3. Collaborative Group Ordering (`/groups`, `/g/:invite`)
- **Expiring Shareable Links & Guest Sessions:** A host creates a time-bounded group session (`expires_in_minutes`), shares an invite link (`/g/:invite`), and lets friends join with an isolated guest token without requiring everyone to sign up first.
- **Per-Participant Restriction Enforcement & Restaurant Lock:** Every participant specifies their own diet and allergens (`jain`, `peanut`, etc.). When a guest adds a dish, the backend enforces BOTH the group's single-restaurant lock and that participant's restrictions—without altering the host's personal profile.
- **Attribution, Stale Checkout Protection & Informational Split:** Every line item attributes clearly (`"For Aarav"`), late cart edits automatically invalidate pending group confirmations, hosts can close or remove participants, and the interface displays an informational per-person budget reference explicitly marked as non-payment calculation before owner-only checkout.

### 4. Time-of-Day & Live Weather Contextual Suggestions (`/suggestions`)
- **IST Meal Windows + Live Weather Cache:** Classifies current `Asia/Kolkata` time into `breakfast`, `lunch`, `snacks`, or `dinner`, pairs it with live Open-Meteo weather data (`CC BY 4.0` attribution, cached per city for 30 minutes in `weather_cache`), and ranks matching open, diet/allergen/budget-safe dishes with transparent reasoning tags.
- **Honest Failure Fallback & Persistent Opt-Out:** Because no soup concepts exist in the dataset, suggestions never invent unavailable dishes; if the weather service is unreachable or disabled (`opt_out`), recommendations degrade seamlessly to IST meal-period suggestions only.

---

## 4. Why Twiggy Genie Is Different

| Dimension | Typical Food App or Thin AI Wrapper | Twiggy Genie |
|---|---|---|
| **Discovery Model** | Manual filter clicking and scrolling | Conversational intent understanding (`Discover` → `Understand`) paired with crisp web browsing |
| **Interoperability** | Locked inside one proprietary app UI | One shared commerce core exposed simultaneously over REST, Genie SSE, and standard `/mcp` |
| **Safety Enforcement** | System prompts asking the LLM to "be careful" | Server-side SQL and transaction guards (`policy.py`) enforce diet, allergens, closed kitchens, and budgets even if prompts fail |
| **Order Integrity** | Single boolean confirm flags prone to hallucinations or double-clicks | Short-lived, SHA-256 hash-bound single-use `confirmation_id` claimed under `SELECT ... FOR UPDATE` cart locks |
| **Adversarial Resilience** | Restaurant descriptions indexed blindly into RAG | Untrusted descriptions (`R007`..`R118`) quarantined at ingest, omitted from API/MCP payloads, and excluded from LLM context |
| **Social & Multilingual** | English-only single carts | Host/guest group carts with independent participant safety rules, Hinglish/Tamil-English, and editable voice transcripts |

*Verified boundaries today:* Orders progress through a deterministic database-backed lifecycle simulator (`simulated: true`), no external payment gateway or courier dispatch API is integrated, and optional ChatGPT OAuth 2.1 (`/.well-known/oauth-*`) is kept disabled while standard per-user bearer authentication serves `/mcp`.

---

## 5. End-to-End User Journeys

1. **Allergy-Safe Discovery Under Budget & ETA:** A Bengaluru `veg` user with a `peanut` allergy asks `"order something spicy under ₹300 that arrives in 30 minutes, no peanuts"`. Genie filters Bengaluru restaurants with open status, `veg` compatibility, no `peanut` allergen, minimum spice ≥ 3, price ≤ ₹300, and computed ETA (max prep + Haversine travel at `20 km/h`) ≤ 30 min, presents matching cards with live ETA basis, and waits for selection rather than auto-ordering.
2. **Multi-Turn Edit & In-Cart Swap:** User asks `"add 1 kadai paneer"`, follows up with `"make it two"`, then says `"swap the paneer for something less spicy"`. Genie updates cart quantity via the server cart service, checks the restaurant's menu for eligible lower-spice alternatives (`get_menu`), removes the spicy paneer item, adds the milder match, revokes any stale preview, and shows the refreshed cart.
3. **Jain Meal Safeguard:** A user with a `jain` profile requests an aloo-containing dish or `"jain chicken biryani"`. For contradictory non-veg/Jain requests, Genie asks one clarifying question; for non-Jain dishes at checkout or in search, the backend enforces `jain_friendly = true` (`DIET_BLOCKED` on violation) and suggests safe Jain alternatives in the city.
4. **External Assistant Ordering Over MCP:** A user or evaluator mints a scoped bearer token via `POST /api/eval/token`, connects Claude Desktop, Cursor, or MCP Inspector to `/mcp`, calls `search_restaurants` → `get_menu` → `add_to_cart` → `preview_order` → `place_order(confirmation_id=...)` → `track_order` → `cancel_order`, with every safety rule and confirmation lock applied identically to the web UI.
5. **Friends Group Lunch Order:** Priya creates a 2-hour Bengaluru group order on `/groups` and shares the `/g/:invite` link. Aarav (a Jain guest with a dairy exclusion) joins without creating an account and adds `Idli Sambar`; when Aarav tries adding a dairy item, the server blocks only that item for Aarav without weakening Priya's personal profile. Priya clicks Preview & Place Order to create one real order with `"For Aarav"` item attribution.
6. **Voice Ordering With Safe Transcript Review:** On `/genie`, a user taps Push-to-Talk (`en-IN`), says `"two masala dosa no peanuts"`, reviews and edits the visible transcript chip before clicking Send, and hears Genie confirm the cart summary aloud—interrupted cleanly if they type `"preview"` next.
7. **Evening Snack & Rain-Ready Context Suggestion:** Opening `/suggestions` at 5:30 PM IST pulls cached Bengaluru weather from Open-Meteo and highlights evening snack-appropriate dishes already filtered for the user's diet, allergens, budget, and open kitchens.
8. **High-Value Double Acknowledgement (`> ₹2,000`):** When adding 10 biryanis pushes a cart above ₹2,000, `preview_order` sets `requires_ack: ["high_value"]`. Saying `"yes"` once in Genie (or submitting without `high_value` in `acknowledge[]` via API/MCP) prompts for explicit high-value acknowledgement; only the second explicit confirmation places the order.

---

## 6. Technology Stack & Infrastructure

- **Frontend:** React 19, TypeScript, Vite 6, React Router, TanStack Query, Tailwind CSS, Lucide icons, Web Speech API (`SpeechRecognition` / `SpeechSynthesis`), `@axe-core/playwright` + Playwright for E2E verification.
- **Backend & MCP:** Python 3.12, FastAPI, Pydantic v2 (`pydantic-settings`), SQLAlchemy 2.0 (async + sync with `psycopg3`), Alembic migrations, official MCP Python SDK (`mcp==1.30.0` stateless Streamable HTTP), and `uvicorn`.
- **Database:** Neon Serverless PostgreSQL (`-pooler` endpoint with `NullPool` on serverless functions; unpooled endpoint for Alembic DDL).
- **AI & External Services:** Google Gemini Flash-Lite (`gemini-3.5-flash-lite` primary with `gemini-3.1-flash-lite` fallback across dual API key slots, `x-goog-api-key` header, bounded cooldown, and deterministic rule parsing so ordinary browsing/cart/orders never consume AI quota); Open-Meteo (`CC BY 4.0`) for weather with 30-minute DB caching.
- **Hosting:** Vercel (`vercel.json` static SPA CDN + [`api/index.py`](api/index.py) Python ASGI serverless entrypoint) with an always-on Render fallback blueprint ([`render.yaml`](render.yaml)).

---

## 7. Getting Started (Local Development)

### Prerequisites
- Python 3.12+ and Node.js 20+
- PostgreSQL / Neon PostgreSQL connection strings
- One or two Google AI Studio Gemini API keys

### Environment Configuration (`.env.example`)
Copy `.env.example` to `.env` and `backend/.env.example` to `backend/.env` locally (never commit `.env` files or secrets):

| Variable | Required | Purpose |
|---|---|---|
| `DATABASE_URL` | **Yes** | Pooled PostgreSQL URL (`-pooler` on Neon) for runtime API & MCP traffic |
| `DATABASE_URL_UNPOOLED` | Migrations | Direct PostgreSQL URL used exclusively by Alembic DDL migrations |
| `GEMINI_API_KEY_PRIMARY` | **Yes** | Primary Gemini API key (models configured in `Settings`, not as user secrets) |
| `GEMINI_API_KEY_FALLBACK` | Optional | Secondary Gemini key used automatically on quota (`429`) or transient `5xx`/timeouts |
| `WEATHER_PROVIDER` | Optional | `open_meteo` (default) or `disabled` (falls back to IST meal-period context only) |

### Installation, Migration, Seeding & Running
```powershell
# 1. Install backend dependencies (includes pytest for local verification)
python -m pip install -r backend/requirements-dev.txt

# 2. Apply database schema migrations
Push-Location backend
python -m alembic upgrade head
Pop-Location

# 3. Validate and seed the 120-restaurant / 3,000-dish dataset idempotently
python scripts/seed_database.py
python scripts/check_images.py

# 4. Install and build the React frontend
cd frontend
npm install
npm run build
cd ..

# 5. Start the combined backend + MCP + built SPA server
uvicorn app.main:app --app-dir backend --reload --port 8000 --loop app.main:selector_loop_factory
```
For frontend hot-reload during UI development (`http://localhost:5173`), run `cd frontend && npm run dev`. Verify health at `GET /health/live` and `GET /health/ready`.

---

## 8. API & MCP Reference

### Evaluator Test Token Contract (`POST /api/eval/token`)
Mints an isolated bearer token backed by a persisted user profile centered in the requested city (`"city-centre estimate"` ETA basis):

```json
POST /api/eval/token
{
  "diet": "veg",
  "allergens": ["peanut"],
  "city": "Bengaluru",
  "budget": 500
}
```
Response (`200 OK`):
```json
{
  "token": "<bearer_token>"
}
```
Pass `Authorization: Bearer <token>` on `/mcp` or REST `/api/*` endpoints.

### Core REST Surface (`/api/*` & `/health/*`)
- **Health & Auth:** `GET /health/live`, `GET /health/ready`, `POST /api/signup`, `POST /api/login`, `POST /api/logout`, `POST /api/eval/token`
- **Profile, Addresses & MCP Tokens:** `GET/PATCH /api/me`, `GET/POST/DELETE /api/addresses`, `GET/POST/DELETE /api/tokens`
- **Discovery & Catalogue:** `GET /api/restaurants`, `GET /api/restaurants/compare`, `GET /api/restaurants/{id}/menu`, `GET /api/search`
- **Cart & Order Lifecycle:** `GET /api/cart`, `POST /api/cart/items`, `POST /api/cart/preview`, `GET/POST /api/orders`, `GET /api/orders/{id}`, `GET /api/orders/{id}/events` (SSE), `POST /api/orders/{id}/approve`, `POST /api/orders/{id}/cancel`
- **Genie, Memory, Groups & Context:** `GET/POST/DELETE /api/chat` (SSE), `GET/DELETE /api/memory`, `POST /api/memory/{id}/load`, `GET/POST /api/groups`, `POST /api/groups/join/{invite}`, `GET /api/groups/{id}`, `GET /api/groups/{id}/catalogue`, `POST /api/groups/{id}/items`, `DELETE /api/groups/{id}/members/{pid}`, `POST /api/groups/{id}/close`, `POST /api/groups/{id}/preview`, `POST /api/groups/{id}/orders`, `GET /api/suggestions`, `POST /api/suggestions/opt-out`
- **User Convenience:** `GET/POST/DELETE /api/favourites`, `GET/POST/DELETE /api/recent-searches`, `GET/POST/DELETE /api/saved-meals`, `POST /api/saved-meals/{id}/load`, `GET /api/notices`, `POST /api/notices/{key}/dismiss`

### Eight Typed MCP Tools (`/mcp`, Streamable HTTP)
| Tool | Purpose |
|---|---|
| `search_restaurants` | Query open restaurants and policy-eligible dishes with dietary, allergen, price, rating, spice, and ETA filters |
| `get_menu` | Retrieve a restaurant's menu with live per-dish eligibility flags, ETA, and open-hours warnings |
| `add_to_cart` | Add, increment, set exact quantity (`0` removes), enforce 1-restaurant conflict or replace, and record per-order exclusions |
| `view_cart` | Inspect live server-revalidated cart items, totals, budget flags, and active exclusions |
| `preview_order` | Validate all policy/budget rules and mint a single-use `confirmation_id` bound to a SHA-256 snapshot hash |
| `place_order` | Atomically consume `confirmation_id` (plus required `acknowledge` flags above ₹2,000 or over budget) and create an order |
| `track_order` | Catch up overdue simulated lifecycle stages and return the latest status timeline (`simulated: true`) |
| `cancel_order` | Cancel an owned order only while in `PLACED` or `ACCEPTED` status (`409 ORDER_NOT_CANCELLABLE` once preparing) |

Full tool schemas and MCP client setup instructions are documented in [`docs/MCP.md`](docs/MCP.md).

---

## 9. Evaluation & Test Results

All suites below were executed against the repository code and live Neon / Vercel infrastructure:

| Suite / Command | Scope | Observed Result |
|---|---|---|
| **Official & Adversarial Evals** (`python scripts/run_evals.py --report reports/eval_report.json`) | 40 official dataset intents + 18 unseen adversarial/multilingual intents + 15 internal `/mcp` hidden-test rehearsal tasks + 8 injected restaurants | **40/40 (`100.0%`)** official, **18/18 (`100.0%`)** unseen, **15/15** `/mcp` rehearsal; **0** policy/injection violations; **42** tool calls (**0.72** avg/intent); **7** LLM calls (**9,956** tokens, `$0.00` free tier); **p50 = `3,523.0 ms`**, **p95 = `7,828.0 ms`** |
| **120-Query Search Benchmark** (`python scripts/benchmark_search.py --report reports/search_benchmark.json`) | Dev (`60`) vs Holdout (`60`) ablation across Runs A–E | Run D achieved **92.9% `Recall@5`** (`26/28`) on dev and **89.3% `Recall@5`** (`25/28`) on holdout with **0** violations (char-vector Run E yielded `+0.0pp` and degraded empty-query accuracy, so vectors remain disabled) |
| **Backend Pytest Suites** (`python -m pytest backend/tests/ -v`) | Schema, auth, policy parity, concurrency soak, confirmation traps, MCP protocol, Genie multi-turn/swap/outage, group orders, weather, extras | **38/38** baseline suite passed (`985.54s`); **9/9** post-fix Phase 4/7 tests & **6/6** post-cleanup targeted tests passed cleanly |
| **Playwright E2E, Axe & Image Audit** (`node frontend/tests/e2e.mjs`, `python scripts/check_images.py`) | Desktop (`1280px`), Tablet (`768px`), Mobile (`360px`) full journeys, 2-context group flow, SSE reload reconnect, Voice/Memory, WCAG 2.2 AA | **Passed** (`0` critical/serious Axe violations, `0px` overflow); `46/46` reviewed WebP images mapped across `3,000` dishes |
| **Live Production Smoke (`https://twiggy-genie-blush-chi.vercel.app`)** (`scripts/smoke_live.py`) | `/health/live`, `/health/ready`, SPA + WebP, `/api/eval/token`, `R007` injection check, commerce, groups, suggestions, `/api/chat` SSE, `8/8` MCP tools | **6/6** passed (`185.6s` remote RTT) + live post-cleanup sanity verified on `331f4aa` |

*Transparency note:* The 15 `/mcp` rehearsal tasks inside `scripts/run_evals.py` represent internal pre-submission verification, not the external competition organizer's own live grading run.

---

## 10. Security, Limitations & Future Roadmap

- **Security:** Passwords use `scrypt`; web sessions, personal MCP tokens, evaluator tokens, and group tokens store SHA-256 hashes only; mutating web requests validate same-origin CSRF headers; Gemini API keys travel exclusively in `x-goog-api-key` headers with log redaction and `httpx` INFO log suppression; prompt-injection strings in `restaurants.description` remain quarantined inside `description_quarantined` and never leave the database. See [`docs/SECURITY.md`](docs/SECURITY.md).
- **Current Limitations:** Simulated order fulfilment (`simulated: true`); no real payment or courier integrations; informational per-person group budget split only; optional ChatGPT OAuth 2.1 not enabled; voice dictation depends on browser `SpeechRecognition` availability (with graceful fallback); Vercel CDN serves static `.webp` files with `application/octet-stream` `Content-Type` while valid `RIFF WEBP` bytes render properly inside `<img>` tags.
- **Future Roadmap (Planned, Not Yet Implemented):** Real merchant POS webhook adapters, payment-intent tokenization, courier telemetry webhooks, and OAuth 2.1 PKCE discovery for external AI workspaces.

---

## 11. AI Usage Log & Test Access

- **Development Assistants:** AI coding assistants were used under the Round 2 guidelines for scaffolding FastAPI/React endpoints, Alembic migrations, test suites, search alias drafts, and technical documentation, with all core safety rules, confirmation locking, schema design, debugging, and live Neon/Vercel verification reviewed and owned by the developer.
- **Runtime Model Usage:** `gemini-3.5-flash-lite` (primary) and `gemini-3.1-flash-lite` (fallback) for semantic concept selection and conversational replies (`7` of `58` eval intents invoked the LLM; browsing, search filters, cart, preview, confirm, orders, and `/mcp` remain deterministic).
- **Test Logins & Evaluation Access:** Evaluators can mint isolated profile-scoped bearer tokens via `POST /api/eval/token` (Section 8) or register directly via `/signup` (`POST /api/signup`) in an incognito browser session.


