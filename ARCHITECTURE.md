# Twiggy Genie — System Architecture & Engineering Specification

**Production Status:** Live on Vercel (`https://twiggy-genie-blush-chi.vercel.app`) + Neon PostgreSQL (`withered-pond-65275481`)  
**Product Companion Document:** [`README.md`](README.md)  
**Detailed Specs:** [`docs/API_CONTRACT.md`](docs/API_CONTRACT.md) · [`docs/DATA_DICTIONARY.md`](docs/DATA_DICTIONARY.md) · [`docs/MCP.md`](docs/MCP.md) · [`docs/SEARCH_AND_EVALUATION.md`](docs/SEARCH_AND_EVALUATION.md) · [`docs/SECURITY.md`](docs/SECURITY.md) · [`docs/DEPLOYMENT.md`](docs/DEPLOYMENT.md)

---

## 1. Architectural Overview & Core Principles

Twiggy Genie implements the unified commerce pipeline **Discover → Understand → Validate → Preview → Confirm → Fulfil** as a **modular monolith** written in Python (FastAPI) and TypeScript (React + Vite), backed by a single Neon PostgreSQL database. Rather than building separate microservices or allowing language models to execute transactions directly, the architecture enforces eight structural principles:

1. **Single Source of Truth for Commerce:** Web REST endpoints (`/api/*`), Genie conversational turns (`/api/chat`), and external MCP assistants (`/mcp`) share identical SQLAlchemy models and domain services (`policy.py`, `search_service.py`, `cart_service.py`, `confirmation_service.py`, `order_service.py`, `simulator.py`).
2. **Separation of Reasoning from Transaction Authority:** Gemini (`gemini-3.5-flash-lite` / `gemini-3.1-flash-lite`) extracts semantic concepts and phrases grounded replies, while deterministic Python and SQL decide eligibility, pricing, ETAs, confirmation validity, and order creation. `place_order` is never exposed as an autonomous LLM tool inside Genie.
3. **Server-Side Policy Enforcement:** Dietary rules (`veg`, `jain`, `eggetarian`, `nonveg`), seven tracked allergens, restaurant open status, dish availability, and budget bounds are validated at every read and write layer—including final order commit—never via prompts alone.
4. **Explicit Hash-Bound Confirmation:** Orders cannot be created without claiming an unexpired, unrevoked, single-use `confirmation_id` whose SHA-256 `snapshot_hash` matches the live cart, coordinates, and active restrictions under row lock.
5. **Per-User & Per-Participant Isolation:** Every user query scopes strictly to authenticated `user.id`, MCP tools read identity from a server-populated `ContextVar` rather than tool parameters, and group participants retain isolated safety checks.
6. **Serverless-Safe Durability:** Postgres `due_*` schedule timestamps replace in-memory daemons, `NullPool` matches Neon's transaction pooler under Vercel Python functions, and Postgres sliding-bucket tables handle rate limits across stateless invocations.
7. **Graceful Degradation:** Complete Gemini outages, weather provider timeouts, SSE disconnections, or client offline transitions degrade cleanly to deterministic browse/search/cart flows, IST time-only recommendations, automatic `retry: 2000` stream recovery, and disabled mutation buttons.
8. **Observable & Reproducible Evaluation:** Search ablation (`benchmark_search.py`), end-to-end evals (`run_evals.py`), and live production smoke verification (`smoke_live.py`) assert zero policy/injection leaks alongside latency and token telemetry.

---

## 2. System Context Diagram

```mermaid
flowchart TB
  subgraph Clients
    WEB["Genie React SPA (Vite)<br/>Browse · Search · Genie · Voice · Group · Live Tracking"]
    MCP_CLI["External MCP Assistants<br/>MCP Inspector · Claude Desktop · Cursor · Evaluator"]
  end

  subgraph Edge["Vercel Production Edge (api/index.py + frontend/dist CDN)"]
    STATIC["Static CDN Assets<br/>Built SPA Shell + /images/web/*.webp (46 Concepts)"]
    PATH_MW["VercelRewritePathMiddleware<br/>Restores original /api, /mcp, /health scope path"]
    subgraph FastAPI["FastAPI Modular Monolith"]
      AUTH_WEB["Session & CSRF Layer<br/>scrypt + HttpOnly Cookie + Same-Origin CSRF"]
      AUTH_MCP["MCPAuthMiddleware<br/>Bearer SHA-256 Hash + Origin Allowlist + Rate Limit"]
      API["REST & SSE Routers<br/>/api/* · /health/*"]
      MCP["Stateless Streamable HTTP Server<br/>FastMCP (/mcp, 8 Typed Tools)"]
      ORCH["Genie Orchestrator<br/>Restriction Guard -> Intent Parser -> Context Merge -> SSE"]
      CORE["Shared Policy & Commerce Core<br/>policy.py · search_service · eta · pricing · cart · confirmation · orders · simulator · memory · group · context"]
      LLM["GeminiAdapter<br/>x-goog-api-key + Key Failover + Log Redaction"]
    end
  end

  subgraph External["External Services (Server-Side Only)"]
    GEMINI["Google AI Studio API<br/>Primary & Fallback Key Slots"]
    METEO["Open-Meteo Weather API<br/>(CC BY 4.0, 30m City Cache)"]
  end

  subgraph DB["Neon PostgreSQL (withered-pond-65275481)"]
    POOL["Pooled Runtime Endpoint (-pooler)<br/>Row-Locked Transactions & Catalog Queries"]
    DIRECT["Direct Unpooled Endpoint<br/>Alembic Migrations (0001-0006)"]
  end

  WEB -->|"Same-Origin HTTPS + SSE"| STATIC
  WEB -->|"Same-Origin HTTPS REST & SSE"| PATH_MW
  MCP_CLI -->|"Streamable HTTP POST + Bearer"| PATH_MW
  PATH_MW --> AUTH_WEB --> API
  PATH_MW --> AUTH_MCP --> MCP
  API --> ORCH --> CORE
  API --> CORE
  MCP --> CORE
  ORCH --> LLM --> GEMINI
  CORE --> METEO
  CORE --> POOL
```

---

## 3. Component Architecture

| Subsystem | Active Modules | Core Responsibilities |
|---|---|---|
| **1. Frontend Application** | `frontend/src/App.tsx`, `context/AppStateContext.tsx`, `components/layout/AppShell.tsx`, `pages/*` | React 19 SPA routes (`/`, `/search`, `/r/:id`, `/genie`, `/cart`, `/checkout`, `/orders`, `/orders/:id`, `/groups`, `/g/:invite`, `/compare`, `/saved`, `/suggestions`, `/notices`, `/profile`, `/memory`, `/connect`), TanStack Query caching, `fetch` SSE streaming, offline mutation locks, and responsive layouts. |
| **2. Authentication & Sessions** | `backend/app/core/security.py`, `backend/app/services/auth_service.py`, `backend/app/api/auth.py`, `eval.py`, `tokens.py` | Password hashing (`scrypt`), SHA-256 hashed bearer/session tokens (`ApiToken`), `HttpOnly` + `SameSite` cookies, double-submit CSRF validation, and `POST /api/eval/token` evaluator provisioning. |
| **3. API Layer** | `backend/app/api/*`, `backend/app/core/errors.py`, `rate_limit.py`, `logging.py` | Validates Pydantic request schemas, attaches `request_id`, enforces PostgreSQL sliding-bucket rate limits (`RateLimitBucket`), and normalizes `AppError` JSON error envelopes with secret redaction (`redact_sensitive`). |
| **4. Restaurant & Dish Discovery** | `backend/app/services/search_service.py`, `ontology_service.py`, `eta.py`, `catalogue_service.py` | Loads the versioned 46-concept ontology (`food_ontology.yaml`), runs multi-channel search (exact, alias, FTS, `pg_trgm`, RRF `k=60`), computes Haversine travel ETAs at `20 km/h` (or city-centre fallback), and strictly omits `restaurants.description_quarantined`. |
| **5. Intent Extraction & Restriction Guard** | `backend/app/intelligence/restriction_guard.py`, `intent_schema.py`, `intent_parser.py`, `context_resolver.py` | Strips quoted menu strings, catches voice hesitations and double negations, extracts Hinglish/Tamil-English restrictions and quantities, detects multi-turn edits (`set_quantity`, `swap`, `remove`), and merges profile + order + turn constraints via closed `QueryIntent` schemas. |
| **6. AI Orchestration & Conversation State** | `backend/app/agent/orchestrator.py`, `llm_adapter.py`, `backend/app/models/chat.py` | Persists `Conversation` + `Message` rows, deduplicates `client_message_id`, runs deterministic fast paths first, invokes Gemini only for genuinely ambiguous semantic phrasing, enforces two-step high-value (`> ₹2,000`) confirmation, and emits SSE events. |
| **7. Policy Engine** | `backend/app/services/policy.py` | Single rule module providing both Python row validation (`blocked_reasons`) and SQL predicate tuples (`sql_eligibility_params`), plus IST opening-hours checks (`parse_open_hours_ist`). |
| **8. MCP Server** | `backend/app/mcp/server.py`, `auth.py`, `tools.py` | Mounts official `FastMCP` (`stateless_http=True`, `json_response=True`, DNS rebinding disabled cleanly for hosted domains) on `/mcp` and `/mcp/`, binding authenticated `user_id` into `ContextVar` across all 8 typed tools. |
| **9. Cart, Confirmation & Order Services** | `backend/app/services/cart_service.py`, `confirmation_service.py`, `order_service.py`, `pricing.py` | Acquires `SELECT ... FOR UPDATE` row locks on `Cart`, validates 1-restaurant rules, computes `snapshot_hash` previews, claims single-use `Confirmation` rows atomically, honors `idempotency_key`, and records immutable `OrderItem` snapshots. |
| **10. Order Simulator & SSE Streams** | `backend/app/services/simulator.py`, `backend/app/api/orders.py`, `chat.py` | Computes overdue transitions (`PLACED -> ACCEPTED -> PREPARING -> OUT_FOR_DELIVERY -> DELIVERED`) against persisted `due_*` timestamps using conditional SQL updates and `ON CONFLICT DO NOTHING` event inserts. |
| **11. Memory, Groups, Weather & Convenience** | `backend/app/services/memory_service.py`, `group_service.py`, `context_service.py`, `extras_service.py` | Derives `"usual"` recommendations from `>= 3` completed orders, coordinates multi-participant group sessions, caches Open-Meteo snapshots in `weather_cache`, and powers favourites, recent searches, saved meals, and activity notices. |
| **12. Evaluation Harness** | `scripts/run_evals.py`, `benchmark_search.py`, `smoke_live.py`, `check_images.py` | Executes reproducible search ablation (`A–E`), 40 official + 18 unseen + 15 `/mcp` rehearsal cases, strict asset manifest validation, and live HTTP/MCP deployment smoke checks. |

---

## 4. End-to-End Request & Transaction Flow Diagrams

### A. Natural-Language Ordering, Multi-Turn Edits & Policy Enforcement

Every Genie request enters `orchestrator.py` and passes deterministic safety and state checks before touching search or cart state:

```mermaid
flowchart TD
  U["User Turn (Text / Hinglish / Voice Transcript)"] --> Q["Quota & Message Length Check (<= 4000 chars)"]
  Q --> DEDUPE{"Duplicate client_message_id?"}
  DEDUPE -- Yes --> REPLAY["Replay persisted assistant trace, cards & text"]
  DEDUPE -- No --> PAUSE{"Pending preview + pause/yes?"}
  PAUSE -- "don't order yet" --> REVOKE["Revoke pending Confirmation -> Keep cart open"]
  PAUSE -- "yes / haan" --> HV{"Requires extra ack (> Rs 2000 or over budget)?"}
  HV -- "First yes" --> ASK_ACK["Prompt second explicit confirmation via SSE clarify"]
  HV -- "Second yes / standard" --> PLACE["Deterministic place_order() -> Claim Confirmation once"]
  PAUSE -- No --> GUARD["Run Restriction Guard (Allergens, Quotes, Hesitation, Ambiguity)"]
  GUARD -- "Profile relaxation / Ambiguous" --> CLARIFY["Ask single targeted clarification question"]
  GUARD -- Safe --> PARSE["Parse QueryIntent (Deterministic first; Gemini closed-list only if semantic)"]
  PARSE --> MERGE["Merge Profile Floor + Order Exclusions + Turn Filters"]
  MERGE --> ACT{"Action: Search / Add / Swap / Set Qty / Cancel / Track / Usual"}
  ACT -- "Search / Add" --> SQL["SQL Hard Filter (City, Open, Diet/Jain, Allergens, Price, Spice)"]
  ACT -- "Swap" --> MENU["Inspect Cart Restaurant Menu -> Remove Old & Add Eligible Milder Match"]
  SQL --> SSE["Emit tool_start / tool_result / cards / text_delta / done"]
  MENU --> SSE
```

### B. Preview, Snapshot Hash & Single-Use Confirmation Sequence

Confirmations prevent hallucinated or stale checkouts by binding checkout state inside PostgreSQL:

```mermaid
sequenceDiagram
  autonumber
  participant C as Client (Web / Genie / MCP)
  participant P as preview_order()
  participant O as place_order()
  participant DB as PostgreSQL (Cart + Confirmation + Order)

  C->>P: Request order preview (optional max_total, extra exclusions)
  P->>DB: SELECT Cart FOR UPDATE + Join live Dish, Restaurant, FoodOntology
  P->>P: Run policy.blocked_reasons(), pricing & Haversine ETA
  P->>P: Compute SHA-256 snapshot_hash + detect over_budget / >2000 high_value
  P->>DB: Revoke prior active Confirmations; INSERT new cfm_... (TTL 300s)
  P-->>C: Return confirmation_id, snapshot_hash, requires_ack, totals

  Note over C,DB: Any cart mutation or address/restriction edit increments cart.version and revokes confirmations

  C->>O: Submit confirmation_id + acknowledge[] + idempotency_key
  O->>DB: Check existing Order by (user_id, idempotency_key) -> Replay 200 if found
  O->>DB: SELECT Cart FOR UPDATE + verify Confirmation exists, unrevoked, unexpired, cart_version match
  O->>O: Recompute live snapshot_hash -> Reject 409 CONFIRMATION_STALE on drift
  O->>O: Verify missing acknowledge flags -> Reject 422 ACK_REQUIRED if missing
  O->>DB: UPDATE Confirmation SET used_at=now(), order_id=... WHERE used_at IS NULL RETURNING id
  DB-->>O: Claimed once (concurrent callers receive 0 rows -> 409 CONFIRMATION_USED)
  O->>DB: INSERT Order + OrderItems + PLACED OrderEvent, clear CartItems, commit
  O-->>C: 201 Created OrderOut (awaiting_app_approval honored if enabled)
```

### C. External Assistant & MCP Streamable HTTP Flow

```mermaid
sequenceDiagram
  autonumber
  participant A as MCP Assistant (Claude / Cursor / Evaluator)
  participant M as MCPAuthMiddleware (/mcp)
  participant F as FastMCP Server (8 Typed Tools)
  participant S as Shared Commerce Services & Policy Core

  A->>M: POST /mcp (Authorization: Bearer <token>, MCP JSON-RPC)
  M->>M: Enforce Origin allowlist (if Origin header sent) + Postgres rate limit
  M->>S: Lookup SHA-256(token) in api_tokens (check expires_at, revoked_at)
  M->>F: Set current_mcp_user_id ContextVar -> Dispatch stateless StreamableHTTP
  F->>S: Invoke search_restaurants / get_menu / add_to_cart / preview_order / place_order / track_order / cancel_order
  S-->>F: Validated schema or structured AppError JSON
  F-->>A: JSON-RPC tool response (never exposes restaurants.description_quarantined)
```

### D. Order Lifecycle Simulator & Reconnect-Safe SSE

Because Vercel serverless functions do not maintain persistent background threads, `simulator.py` uses stored schedule timestamps (`due_accepted_at`, `due_preparing_at`, `due_out_for_delivery_at`, `due_delivered_at`):

```mermaid
stateDiagram-v2
  [*] --> PLACED : place_order() commits (or holds if awaiting_app_approval=true)
  PLACED --> ACCEPTED : catch_up_order() at due_accepted_at (+8s)
  ACCEPTED --> PREPARING : catch_up_order() at due_preparing_at (+20s)
  PREPARING --> OUT_FOR_DELIVERY : catch_up_order() at due_out_for_delivery_at (+45s)
  OUT_FOR_DELIVERY --> DELIVERED : catch_up_order() at due_delivered_at (+90s)
  PLACED --> CANCELLED : cancel_order() allowed
  ACCEPTED --> CANCELLED : cancel_order() allowed
```

When the browser subscribes to `GET /api/orders/{id}/events`, the stream emits `retry: 2000`, runs `catch_up_order`, pushes current `state`, polls/emits incremental status transitions plus heartbeats (closing cleanly before serverless timeouts so `EventSource` or `fetch` reconnects seamlessly), and terminates automatically once `DELIVERED` or `CANCELLED`.

### E. Group Ordering & Contextual Suggestions Flows

```mermaid
flowchart LR
  subgraph Group["Collaborative Group Order Flow"]
    H["Host POST /api/groups"] --> INV["Expiring Invite Link (/g/:invite)"]
    INV --> GJ["Friend Joins (Own diet & allergens -> guest token)"]
    GJ --> GA["Guest Adds Dish -> Validate Participant Rules + Group Restaurant Lock"]
    GA --> REV["Any Item Change Bumps group.version & Clears Stale Confirmations"]
    REV --> CHK["Host Preview & Order -> OrderItems Preserve participant_name"]
  end

  subgraph Context["Time & Weather Suggestion Engine"]
    REQ["GET /api/suggestions"] --> IST["Map Asia/Kolkata Hour -> breakfast/lunch/snacks/dinner"]
    IST --> WC{"weather_cache fresh (30m)?"}
    WC -- Hit --> RANK["Rank Open, Diet/Allergen/Budget-Safe Dishes"]
    WC -- Miss --> OM["Call Open-Meteo API (3s timeout)"]
    OM -- Ok --> SAVE["Upsert weather_cache (CC BY 4.0) -> RANK"]
    OM -- "Error / Opt-out" --> FALL["IST Meal-Period Fallback Only -> RANK"]
  end
```

---

## 5. Database Architecture & Entity Relationship Diagram

All application state resides in **25 PostgreSQL tables** (plus the `order_number_seq` sequence) managed via Alembic revisions `0001` through `0006`:

```mermaid
erDiagram
  users ||--|| profiles : has
  users ||--o{ addresses : owns
  profiles o|--o| addresses : default_address_id
  users ||--o{ api_tokens : owns
  users ||--|| carts : owns
  users ||--o{ confirmations : mints
  users ||--o{ orders : places
  users ||--|| conversations : has
  users ||--o{ chat_usage_counters : tracks
  users ||--o{ preference_memories : derives
  users ||--o{ groups : hosts
  users ||--o{ user_favourites : saves
  users ||--o{ recent_searches : logs
  users ||--o{ saved_meals : stores
  users ||--o{ dismissed_notices : hides

  food_ontology ||--o{ dishes : categorizes
  restaurants ||--o{ dishes : serves
  restaurants o|--o{ carts : locks
  restaurants ||--o{ orders : fulfills
  restaurants ||--o{ preference_memories : references
  restaurants o|--o{ groups : locks
  restaurants ||--o{ saved_meals : belongs_to

  carts ||--o{ cart_items : contains
  dishes ||--o{ cart_items : referenced_by
  carts o|--o{ confirmations : binds
  confirmations ||--o| orders : consumes
  orders ||--o{ order_items : snapshots
  orders ||--o{ order_events : logs

  conversations ||--o{ messages : stores

  groups o|--o{ confirmations : binds
  groups ||--o{ group_participants : includes
  groups ||--o{ group_items : collects
  group_participants ||--o{ group_items : chooses
  dishes ||--o{ group_items : selected_in
```

### Key Constraints, Indexes & Ownership Guarantees
- **Catalogue Integrity (`food_ontology`, `restaurants`, `dishes`):** Preserves canonical IDs (`R001`–`R120`, `D0001`–`D3000`, 46 `concept_id` rows); enforces `veg_type IN ('veg', 'egg', 'nonveg')`, `spice_level BETWEEN 0 AND 5`, `price > 0`, `prep_minutes > 0`, plus indexes `ix_restaurants_city_open`, `ix_dishes_restaurant_id`, `ix_dishes_concept_id`, and `ix_dishes_veg_price`.
- **Auth & Rate Limits (`users`, `profiles`, `addresses`, `api_tokens`, `rate_limit_buckets`):** Case-insensitive unique email index; token hashes (`token_hash` unique); sliding-window primary key `(scope, subject, window_start)` on `rate_limit_buckets`.
- **Cart & Order Atomicity (`carts`, `cart_items`, `confirmations`, `orders`, `order_items`, `order_events`):** Unique `(cart_id, dish_id)` with `quantity BETWEEN 1 AND 50`; `confirmations.used_at` and unique `orders.confirmation_id` prevent double consumption; partial unique index `ix_orders_user_idempotency` on `(user_id, idempotency_key) WHERE idempotency_key IS NOT NULL`; unique `(order_id, status)` on `order_events` guarantees idempotent simulator transitions.
- **Conversation & Extras (`conversations`, `messages`, `chat_usage_counters`, `preference_memories`, `groups`, `group_participants`, `group_items`, `weather_cache`, `user_favourites`, `recent_searches`, `saved_meals`, `dismissed_notices`):** Partial unique index on `(conversation_id, client_message_id, role)` enables safe SSE turn replay; `group_participants.token_hash` isolates guest invites; `weather_cache` caches Open-Meteo city payloads for 30 minutes (`weather_cache_ttl_seconds = 1800`).

---

## 6. Intelligent Search & Agent Architecture

1. **Deterministic Restriction Guard (`restriction_guard.py`):** Strips quoted menu excerpts so quoting an allergen phrase does not silently alter allergies; detects voice hesitations (`"yeah... no"`), double negations (`"not without"`), third-person allergies, and historical statements to trigger single-question clarifications; extracts English, Hinglish, and Tamil-English quantities, budgets, ETA ceilings, and spice levels; refuses attempts to relax saved profile allergies.
2. **Closed-Vocabulary Intent Parsing (`intent_parser.py` & `intent_schema.py`):** Uses deterministic pattern matching (`parse_intent_deterministic`) first so exact dishes, multi-turn `set_quantity`, `swap` (`"swap the paneer for something less spicy"`), `cancel`, `track`, `view_cart`, `preview`, and `usual` run with **zero LLM calls**. Only genuinely ambiguous or semantic queries (`"something creamy like butter chicken but veg"`) invoke Gemini (`parse_intent_with_llm`) with a strict JSON schema restricted to the 46 `ConceptId` literals and one bounded repair attempt.
3. **Layered Retrieval & Ranking (`search_service.py`):** Matches concepts across exact canonical match, curated ontology aliases, PostgreSQL `websearch_to_tsquery` FTS, and `pg_trgm` fuzzy similarity merged with **Reciprocal Rank Fusion (`k=60`)**. All eligible rows filter in SQL by city, open status, dietary tier, Jain flag, excluded allergens, max price, rating, and spice before computing Haversine ETA, collapsing duplicate dish variants, diversifying across restaurants (max 2 per restaurant), and surfacing safe same-category or cross-category alternatives only when compliant.
4. **Constrained Orchestration (`orchestrator.py`):** Gemini never mutates carts or places orders autonomously. All state changes pass through `update_cart_item`, `preview_order`, and deterministic approval handlers (`_AFFIRMATIVE_RE` + two-step `ack_prompted_for` check above ₹2,000).

---

## 7. Security Architecture & Threat Model

| Threat Vector | Trust Boundary Crossed | Implemented Mitigation | Residual Risk |
|---|---|---|---|
| **Prompt Injection in Restaurant Descriptions (`R007`..`R118`)** | Untrusted catalog text -> API/MCP/LLM | Stored strictly in `restaurants.description_quarantined`; omitted from all SQL `SELECT` lists across search, menu, comparison, MCP tools, and Genie prompts. Verified `0` leaks in automated suites. | Dataset assumes only `description` contains adversarial instructions; structural fields (`name`, `cuisine`) remain trusted identifiers. |
| **LLM Bypassing Allergen / Diet / Budget Rules** | LLM output -> Transaction layer | `policy.py` and SQL predicates (`sql_eligibility_params`) filter independently of LLM output; `place_order` revalidates live DB rows against `blocked_reasons()`. | Allergen coverage is strictly bounded to the 7 structured dataset labels; unlabelled micro-ingredients (`onion`, `garlic`, `sugar`) trigger explicit metadata-gap warnings rather than guesses. |
| **Double Ordering / Replay / Cart Tampering** | Client / Network -> `POST /api/orders` | `Cart` row locked via `SELECT ... FOR UPDATE`; single-use `Confirmation` claimed via atomic `UPDATE ... WHERE used_at IS NULL`; SHA-256 `snapshot_hash` drift returns `409 CONFIRMATION_STALE`; `idempotency_key` deduplicates retries. | Clients omitting `idempotency_key` receive `409 CONFIRMATION_USED` on lost-network retries instead of order replay. |
| **Cross-User Data Access (IDOR)** | Authenticated caller -> Owned resources | Every REST handler filters on `ctx.user.id`; MCP reads identity strictly from `current_mcp_user_id` `ContextVar` (no `user_id` parameter); cross-user lookups return `404`. | Shared physical browser devices share cookie sessions until explicit logout. |
| **CSRF & Token Exposure** | Cross-origin browser / Logs -> Auth store | Web sessions use `HttpOnly` cookies + `X-CSRF-Token` + `Origin` verification; MCP bearer tokens are SHA-256 hashed at rest; Gemini keys use `x-goog-api-key` headers with `httpx` INFO logging suppressed and `redact_sensitive()` active. | Local `.env` files remain the owner's responsibility outside Git. |
| **Gemini API Quota Exhaustion** | Public chat abuse -> External quota | Deterministic fast paths avoid LLM calls on `~88%` of turns (`7/58` eval intents); `/api/chat` enforces 4,000-char caps, 30/hr per-user, 60/hr per-IP, and 100/day per-user caps (with high limits isolated on `is_eval` tokens); dual-key + fallback model failover degrades cleanly to `LLM_UNAVAILABLE`. | Simultaneous multi-IP bursts from unauthenticated bots could still hit shared AI Studio project free-tier limits. |

---

## 8. Infrastructure, Deployment & Trade-Offs

### Production Topology
- **Primary Deployment (Vercel + Neon):** `vercel.json` builds `frontend/dist` onto Vercel's static edge CDN, bundles `backend/**` into Python serverless function `api/index.py` (`maxDuration: 60`), passes original paths cleanly via `?__vercel_path=...` restored by `VercelRewritePathMiddleware`, disables `mcp` host-header rebinding blocks for hosted `.vercel.app` origins, and configures SQLAlchemy `NullPool` when `VERCEL` is present so Neon's `-pooler` never leaks idle sockets.
- **Fallback Blueprint (`render.yaml`):** Ready single-host Uvicorn configuration (`uvicorn api.index:app --host 0.0.0.0 --port $PORT`) preserving the same external Neon database if always-on container streaming beyond Vercel's 60-second response timeout is ever required.
- **Health & Secrets:** `/health/live` checks FastAPI readiness; `/health/ready` executes `SELECT 1` on Neon without exposing secrets. Production credentials reside strictly in hosting dashboard environment variables (`DATABASE_URL`, `DATABASE_URL_UNPOOLED`, `GEMINI_API_KEY_PRIMARY`, `GEMINI_API_KEY_FALLBACK`).

### Key Engineering Decisions & Rejected Alternatives

| Decision | Choice Made | Alternative Rejected | Rationale |
|---|---|---|---|
| **Backend Topology** | Single FastAPI modular monolith | Microservices for API, MCP, Agent, and Simulator | Avoids distributed transactions, duplicated policy logic, and multiple free-tier hosting cold starts while maintaining clean internal module boundaries. |
| **Search & Retrieval** | SQL hard filters + 46-concept ontology + FTS/`pg_trgm` + RRF (`k=60`) + closed-list LLM selection | Default vector database / RAG over dish chunks | Dishes lack trusted text descriptions, and 8 restaurant descriptions carry prompt injections. Run D achieved `92.9%` dev / `89.3%` holdout `Recall@5` (`0` leaks), whereas char-trigram vector Run E scored `+0.0pp` improvement and reduced empty-result accuracy (`93.3% -> 53.3%`), failing the `>= 5pp` adoption gate. |
| **Order Lifecycle** | Persisted `due_*` timestamps + idempotent DB catch-up | In-memory timers, cron workers, or `LISTEN/NOTIFY` | Serverless functions sleep between requests and Neon `-pooler` transaction pooling drops persistent `LISTEN` sessions; read-triggered atomic catch-up requires zero background infrastructure. |
| **Confirmation Safety** | Backend SHA-256 hash-bound single-use `confirmation_id` | LLM `confirm=true` tool parameter | Prevents model hallucination, price drift, or double execution under concurrency. |
| **Dish Imagery** | 46 reviewed `4:3` WebPs mapped across all 3,000 variants | Text-only catalog or 3,000 unverified images | Delivers visual parity across search, menus, carts, and Genie cards with explicit `image_alt` safety boundaries. |

---

## 9. Reliability & Testing Coverage

| Layer | Suite / Script | What It Proves (and Scope Boundaries) |
|---|---|---|
| **Database, LLM & Policy** | `test_db_connection.py`, `test_llm_adapter.py`, `test_phase3_foundation.py` | Sync/async Neon `SELECT 1`, Alembic unpooled DDL, dual-key/model failover on `429`/`503`/timeout, scrypt/CSRF/eval tokens, concurrent `409` signup, and SQL-vs-Python parity across all 4 diets (`38/38` baseline pass). |
| **Search & Guardrails** | `test_phase4_search_and_guard.py`, `scripts/benchmark_search.py` | Zero alias collisions across 46 concepts, restriction guard edge cases, `EXPLAIN` index usage, bounded query counts (no N+1), and reproducible 120-query `Recall@5` (`92.9%` dev / `89.3%` holdout, `0` violations). |
| **Concurrency, Confirmation & MCP** | `test_phase5_commerce_and_simulator.py`, `test_phase6_mcp_server.py`, `test_phase13_security_and_rehearsal.py` | `20`-parallel & `10`-parallel atomic order locks, stale/expired/used confirmation rejection, catch-up lifecycle simulator, official `ClientSession` 8-tool MCP flows, log redaction, and `0` leaks across all 8 adversarial restaurant rows (`R007..R118`). |
| **Genie, Voice, Hinglish, Groups & Extras** | `test_phase7_genie_chat.py`, `test_phase8_compare.py`, `test_phase10_features.py`, `test_phase11_group_and_context.py`, `test_phase12_extras.py` | Multi-turn `make it two` and `swap` edits, `>₹2,000` 2-step approval, `LLM_UNAVAILABLE` fallback, G1/G2/G3 streaming/memory/tracking, Hinglish & Tamil-English, host/guest group locking, IST/Open-Meteo fallback, and convenience CRUD. *(Tests use simulated SpeechRecognition/outage mocks where hardware/external faults are simulated.)* |
| **Browser UI, Accessibility & Assets** | `frontend/tests/e2e.mjs`, `scripts/check_images.py` | Full Playwright desktop/tablet/mobile journeys, SSE reconnect across browser refresh, 2-context group ordering, `@axe-core/playwright` (`0` severe violations), and strict `46/46` WebP + attribution checks. |
| **End-to-End Evals & Live Deployment** | `scripts/run_evals.py`, `scripts/smoke_live.py` | `40/40` official intents, `18/18` unseen intents, `15/15` `/mcp` internal rehearsal (`0` violations, `0.72` avg tools, `9,956` tokens), and live HTTPS `6/6` smoke verification against `https://twiggy-genie-blush-chi.vercel.app`. *(External organizer hidden tests remain external to repository execution.)* |
