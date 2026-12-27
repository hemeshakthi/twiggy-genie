# Twiggy Genie — Production System Architecture

**Status:** Deployed & Live Verified (`https://twiggy-genie-blush-chi.vercel.app` + Neon PostgreSQL `withered-pond-65275481`)  
**Precedence:** Official Buildathon Brief & Portal > Audited Dataset (`dataset/`) > Master Execution Guide > Build Plan V3 > Architecture Review / Product Specs  
**Continuity Commitment:** Keep public GitHub repository (`https://github.com/hemeshakthi/twiggy-genie`) and live deployed application continuously active through **31 January 2027**.

---

## 1. System Overview & Trust Boundaries

Twiggy Genie is a single modular-monolith food-commerce platform exposing three synchronized surfaces over one authoritative PostgreSQL database and one deterministic policy/transaction core:

1. **Twiggy Commerce API (`/api/*`)** — Auth, profiles, addresses, search, menus, carts, order preview/confirmation, order placement, lifecycle simulator, SSE tracking, preference memory, group ordering, context suggestions, and evaluator token provisioning.
2. **Twiggy MCP Server (`/mcp`)** — Stateless Streamable HTTP MCP server using the official MCP Python SDK, exposing the **8 mandatory tools** with per-user bearer authentication.
3. **Twiggy Genie Web Application (`/`)** — Responsive React + TypeScript + Vite SPA covering standard food browsing and conversational AI/voice ordering (`S01`–`S21`) against the exact same server cart, policy, and order state.

```mermaid
flowchart TB
  subgraph Clients
    WEB["Browser UI (React + Vite + TanStack Query)<br/>Browse · Search · Genie · Voice · Group · Tracking"]
    MCP_C["External MCP Clients<br/>MCP Inspector · Claude Desktop · Cursor · (Optional OAuth Client)"]
    EVAL["Competition Evaluator<br/>POST /api/eval/token + /mcp"]
  end

  subgraph Edge["Public HTTPS Origin (Vercel Preferred; Render Fallback After Spike)"]
    STATIC["Built Vite Assets + /images/web/*.webp"]
    subgraph FastAPI["Modular Monolith FastAPI Service"]
      AUTH_WEB["Web Session Auth<br/>(HttpOnly Cookie + CSRF + Origin)"]
      AUTH_MCP["Bearer Token Auth<br/>(SHA-256 Hash Lookup)"]
      API["REST & SSE Routes (/api/*)"]
      MCP["Stateless Streamable HTTP (/mcp)"]
      AGENT["Genie Orchestrator<br/>Guard A -> QueryIntent -> Context Merge -> Tools"]
      LLM["Gemini Adapter<br/>Primary: gemini-3.5-flash-lite<br/>Fallback: gemini-3.1-flash-lite"]
      SERVICES["Shared Commerce & Policy Layer<br/>policy.py · search · eta · pricing · cart · confirmation · orders · simulator · group · memory · context"]
    end
  end

  subgraph External["External APIs (Server-Side Only)"]
    GEMINI["Google AI Studio Gemini API<br/>(2-Key Pool Failover)"]
    WEATHER["WeatherAdapter<br/>(Open-Meteo or Approved Provider; Time-Only Fallback)"]
  end

  subgraph DB["Neon PostgreSQL (withered-pond-65275481)"]
    POOLED["Pooled Runtime Endpoint (-pooler)<br/>App Queries + Row-Locked Transactions"]
    DIRECT["Direct Unpooled Endpoint<br/>Alembic DDL Migrations Only"]
  end

  WEB -->|"Same-Origin REST + Fetch SSE"| API
  WEB --> STATIC
  MCP_C -->|"Streamable HTTP POST + Bearer"| MCP
  EVAL -->|"POST /api/eval/token + /mcp"| API
  EVAL --> MCP
  API --> AUTH_WEB --> SERVICES
  API --> AGENT --> SERVICES
  AGENT --> LLM --> GEMINI
  MCP --> AUTH_MCP --> SERVICES
  SERVICES --> WEATHER
  SERVICES --> POOLED
```

### Core Trust-Boundary Rules
- **LLM is untrusted for decisions:** Gemini parses intent, selects from the closed 46-concept list, and composes grounded replies. It never decides `user_id`, price, allergy/diet eligibility, ETA, restaurant availability, confirmation validity, or order placement (`place_order` is never exposed as an autonomous LLM tool in Genie).
- **Catalogue descriptions are untrusted data:** The 8 prompt-injection strings in `restaurants.description` never enter Gemini prompts, MCP tool outputs, API serializers, or browser DOM.
- **One policy authority:** `backend/app/services/policy.py` (and matching SQL predicates tested for parity) is the single source of truth for search, menu eligibility, cart add/edit, preview, group items, and final `place_order`.

---

## 2. Deployment Topology (Vercel + Neon, with Render Fallback)

Per the updated deployment decision:
- **Preferred Hosting:** **Vercel** serving the React/Vite static frontend + static dish WebPs (`/images/web/*.webp`) and routing `/api/*`, `/mcp`, `/health/*` to Vercel Python Functions (single origin, avoiding cross-origin cookie issues), connected to **Neon PostgreSQL** (`withered-pond-65275481`, already linked and verified with `SELECT 1`).
- **Mandatory Deployment Spike (Gate before locking Vercel backend):** Before committing to Vercel Python Functions for production backend, verify:
  1. FastAPI ASGI routing and startup (`/api/*`, `/mcp`, `/health/*`).
  2. Official MCP Python SDK (`stateless_http=True`, `json_response=True`) Streamable HTTP compatibility on `/mcp`.
  3. Per-user bearer authentication + `/api/eval/token`.
  4. SSE streaming behavior (Genie trace + order tracking within Hobby 300s `maxDuration` + clean client reconnect).
  5. Neon `-pooler` connection behavior under serverless concurrency (`NullPool` when `VERCEL` env is set).
  6. Order simulator persistence and catch-up across idle periods.
  7. Atomic confirmation transactions under concurrent `place_order` calls.
  8. `/health/live` and `/health/ready` checks.
- **Fallback Hosting:** If the spike exposes any incompatibility with Vercel Python ASGI lifespan or MCP Streamable HTTP headers/streaming, host FastAPI + `/mcp` on an always-on **Render** service (keeping frontend on Vercel with documented `SameSite=None; Secure` + CSRF + CORS allowlist, and **keeping the database on Neon** since Render free Postgres expires in 30 days).

---

## 3. Modular Monolith Package Boundaries

### Implemented Core Modules (Production Ready — Migrations `0001`–`0006`)
- `api/index.py`, `vercel.json`, `render.yaml`, `requirements.txt` — Vercel Python ASGI wrapper with `VercelRewritePathMiddleware` restoring rewritten paths (`/api/*`, `/mcp`, `/health/*`), SPA static exclusions, and Render fallback blueprint.
- `backend/app/main.py` — FastAPI factory, CORS/Origin, `RequestContextMiddleware`, error handlers, routers (`/api/*`, `/mcp`, `/images`, SPA fallback).
- `backend/app/core/` — `config.py`, `security.py` (scrypt + SHA-256 tokens + cookies/same-origin CSRF), `rate_limit.py` (Postgres sliding-bucket limiter), `errors.py`, `logging.py` (`redact_sensitive`).
- `backend/app/db/` & `backend/migrations/` — `base.py`, `session.py`, Alembic `0001_phase3_foundation` → `0006_phase12_extras`.
- `backend/app/models/` — `catalogue.py`, `users.py`, `commerce.py`, `chat.py`, `memory.py` (`PreferenceMemory`).
- `backend/app/services/` — `catalogue_service.py`, `ontology_service.py`, `policy.py`, `eta.py`, `pricing.py`, `search_service.py`, `cart_service.py`, `confirmation_service.py`, `order_service.py`, `simulator.py`, `memory_service.py` (G2 derived `usual` >=3 similar orders + live revalidation + delete/clear).
- `backend/app/intelligence/` — `restriction_guard.py` (Layer A, Hinglish & voice hesitation guard), `intent_schema.py`, `intent_parser.py`, `context_resolver.py`.
- `backend/app/agent/` — `llm_adapter.py` (`gemini-3.5-flash-lite` primary / `gemini-3.1-flash-lite` fallback), `orchestrator.py` (G1 correlated tool traces, Hinglish replies, G2 usual, never places order without confirmation).
- `backend/app/mcp/` — `server.py` (Streamable HTTP `stateless_http=True`), `auth.py`, `tools.py` (8 typed tools).
- `backend/app/api/` — `health.py`, `auth.py`, `eval.py`, `profile.py`, `addresses.py`, `tokens.py`, `restaurants.py` (incl. `/compare`), `search.py`, `cart.py`, `orders.py` (incl. G3 `/events` SSE + `/approve`), `chat.py` (G1 SSE), `memory.py` (G2 `/api/memory`), `deps.py`.
- `frontend/src/` — React 19 + TypeScript + Vite SPA covering `S01–S21`, SSE live order updates, Web Speech API push-to-talk + editable transcript + TTS barge-in + fallback, Preference Memory view, and responsive `360px`/tablet/desktop layout.

```text
backend/
  alembic.ini
  migrations/                  # Alembic DDL migrations (runs on DATABASE_URL_UNPOOLED)
  app/
    main.py                    # FastAPI app, CORS/Origin/Security middleware, MCP mount + lifespan
    core/
      config.py                # Typed Pydantic Settings + DoH hostaddr fallback for local DNS
      security.py              # Password hashing (scrypt/Argon2id), CSRF, cookie & bearer token hash
      rate_limit.py            # Postgres-backed or bounded sliding-window rate limits (/api/chat, /api/login, /api/eval/token)
      errors.py                # Stable ErrorResponse envelope + exception handlers
      logging.py               # Structured JSON logs with request_id and secret/PII redaction
    db/
      base.py                  # SQLAlchemy DeclarativeBase
      session.py               # Sync + Async psycopg3 engines (pooled runtime, NullPool on serverless)
    models/                    # SQLAlchemy ORM models (users, catalogue, carts, orders, chat, memory, groups)
    schemas/                   # Strict Pydantic v2 request/response schemas
    services/
      auth_service.py          # Signup (409 on duplicate), login, eval token, personal tokens, web sessions
      catalogue_service.py     # Seed validation/import, restaurant & menu reads, image manifest resolution
      ontology_service.py      # Versioned 46-concept food_ontology.yaml loader + provenance
      policy.py                # Pure deterministic diet, allergen, 3-tier restriction, budget, open/hours rules
      eta.py                   # Haversine + prep_minutes + configured speed (20 km/h) + city-centre fallback
      pricing.py               # Exact sum(unit_price * qty), no invented fees
      search_service.py        # RRF (k=60) + exact/alias/FTS/trigram + SQL hard filters + fallback
      cart_service.py          # Row-locked cart CRUD, 1-restaurant conflict, version bump, preview revocation
      confirmation_service.py  # Unguessable confirmation ID, snapshot hash, TTL, single-use consume
      order_service.py         # Atomic place_order, idempotency, order history, safe cancel, reorder
      simulator.py             # Persisted due timestamps, idempotent catch-up (WHERE status=expected + unique(order_id,status))
      memory_service.py        # Real order-history "usual" (>=3 similar orders), explicit memories, revalidation
      group_service.py         # Expiring invite link, per-participant diet/allergen enforcement, owner-only checkout
      context_service.py       # IST meal-period + WeatherAdapter (Open-Meteo or fallback)
    intelligence/
      restriction_guard.py     # Deterministic regex/negation/quote/Hinglish/Tamil-English guard (Layer A)
      intent_schema.py         # Strict QueryIntent Pydantic schema (closed 46-concept IDs)
      intent_parser.py         # Gemini QueryIntent extraction + 1 bounded repair + deterministic fallback
      context_resolver.py      # Merge profile + order restrictions + cart + last shown results + state
      clarification.py         # Single-question ambiguity/contradiction/missing-referent policy
      ranking.py               # Transparent multi-factor ranking over policy-eligible rows
      response_builder.py      # Grounded replies, trace events, safe no-match explanations
    agent/
      llm_adapter.py           # Provider-independent adapter + Gemini primary/fallback key pool (already built)
      orchestrator.py          # Controlled 10-step Genie state machine (no autonomous place_order)
    mcp/
      server.py                # Official MCP Python SDK Streamable HTTP (stateless_http=True)
      auth.py                  # Bearer token context extractor (no user_id tool param)
      tools.py                 # 8 typed tools delegating to shared services
    api/                       # REST + SSE routers (auth, profile, addresses, restaurants, search, cart, orders, chat, memory, tokens, groups, suggestions, eval, health)
  tests/
scripts/
  audit_dataset.py
  seed_database.py
  check_images.py
  run_evals.py
  benchmark_search.py
frontend/
  src/
    app/                       # Router, QueryClient, Auth/Offline/Status providers
    components/                # Design-system primitives, DishImage, FoodCard, RestaurantCard, TracePanel
    features/                  # S01-S21 feature modules
    api/                       # Typed REST + fetch-SSE clients
```

---

## 4. Architectural Decision Records (ADRs)

| ADR | Decision | Alternatives Rejected | Rationale & Trade-off |
|---|---|---|---|
| **ADR-001** | **Modular Monolith (single FastAPI service + static Vite build)** | Microservices (separate API, MCP, agent, simulator services) | Eliminates distributed transactions, cross-service auth drift, and extra hosting cost within a 5-day solo build; clear internal module boundaries allow clean extraction later. |
| **ADR-002** | **Vercel (Frontend + Python Functions) + Neon Postgres, with Render fallback** | Render free web tier + Render Postgres | Render free web tier sleeps after 15m (~60s cold start breaks evaluator timeouts) and free Postgres expires in 30 days. Neon free tier has no time expiry. Vercel Python + stateless MCP will be verified via deployment spike before final lock. |
| **ADR-003** | **SQL + Exact/Alias/FTS/pg_trgm + Closed-List LLM Selection (no default RAG/pgvector)** | Default pgvector + BGE-M3 + cross-encoder reranker | Audited dataset has only **46 base dish concepts** and **zero dish descriptions or ingredient lists**. Exact/alias/trigram + SQL filtering is deterministic, fast, and auditable. Embeddings (`Run E`) remain gated behind >=5pp Recall@5, 0 violations, and <300ms p95 overhead in our 120-query benchmark. |
| **ADR-004** | **Deterministic `policy.py` + SQL parity; `place_order` withheld from Genie LLM tools** | Prompt-based diet/allergy filtering or autonomous `place_order` tool | Prompt instructions cannot guarantee 0 allergen/diet violations or resist prompt injections. Server code enforces policy at search, menu, cart, preview, and placement; Genie places orders only via deterministic handler after explicit user confirmation (`Yes` or button click). |
| **ADR-005** | **Persisted due timestamps + idempotent DB catch-up simulator** | In-memory `asyncio` timer or `LISTEN/NOTIFY` | Serverless functions sleep between requests and Neon `-pooler` uses transaction pooling (incompatible with `LISTEN/NOTIFY`). Storing `due_at` columns and advancing overdue states atomically with `WHERE status = expected` + `UNIQUE(order_id, status)` on read/track survives restarts and idle gaps with zero duplicate events. |
| **ADR-006** | **46-Concept Illustrative Food Photography (`images/web/*.webp`)** | Text-only UI (`DESIGN_DECISIONS.md` old row) or 3,000 generated photos | Owner explicitly required food photos across the app. Mapping 46 curated 4:3 images across all 3,000 variants yields full visual polish with strict safety disclaimers (images never imply allergens/ingredients; neutral art for restaurants). |
| **ADR-007** | **Gemini Flash-Lite Primary/Fallback Key Pool + Zero-LLM Commerce Paths** | Using Gemini Pro or calling LLM on every browse/cart/confirm step | Free-tier RPD quotas are tight (`gemini-3.5-flash-lite` verified on both projects, `gemini-3.1-flash-lite` fallback). Keeping browse, SQL search, cart, preview, confirm, track, and cancel at **0 LLM calls** + rate-limiting `/api/chat` preserves quota through 31 Jan 2027. |
| **ADR-008** | **Same-Origin Web Auth (`HttpOnly` Cookie + CSRF) + Separate Hashed Bearer Tokens for MCP** | Storing bearer/JWT tokens in `localStorage` | Prevents XSS token exfiltration in browser while giving MCP clients/evaluators clean `Authorization: Bearer` tokens stored as SHA-256 hashes at rest. |
