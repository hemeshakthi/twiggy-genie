# Twiggy Genie

> **Twiggy Genie** is an AI-first food ordering platform unifying a deterministic FastAPI commerce backend, a stateless Streamable HTTP MCP server (8 typed tools), and a React/Vite web app over one Neon PostgreSQL database. Dietary, Jain, allergen, closed-restaurant, budget, and single-use confirmation guardrails are enforced strictly server-side with row-level locking, prompt-injection quarantine, and Gemini primary/fallback quota protection. Built with a 46-concept culinary ontology (`0` policy violations across `120` restaurants / `3,000` dishes), live order-tracking SSE, Hinglish/Tamil-English/voice support, group ordering, and time/weather suggestions.

Three integrated surfaces over one PostgreSQL database and one deterministic policy/transaction layer:

1. **Twiggy Commerce API (`/api/*`)** — Auth, profiles, saved addresses, restaurant & dish search, menus, carts, order preview/confirmation, simulated lifecycle tracking, preference memory, and group ordering.
2. **Twiggy MCP Server (`/mcp`)** — Stateless Streamable HTTP MCP endpoint with 8 typed tools and per-user bearer auth.
3. **Twiggy Genie Web App (`/`)** — Responsive React + TypeScript + Vite UI with conversational ordering, voice, Hinglish/Tamil-English, 46-concept food photography, group ordering, and time/weather context.

---

## Current Build Status (Live Deployed & End-to-End Verified on Vercel + Neon PostgreSQL)

> **Live Production URL:** `https://twiggy-genie-blush-chi.vercel.app` (verified end-to-end across REST API, Streamable HTTP `/mcp` with all 8 tools, Genie `/api/chat` SSE, and live React browser UI; [`reports/smoke_live.json`](reports/smoke_live.json))

| Component | Status | Verification |
|---|---|---|
| **Neon PostgreSQL + Alembic (`0001`–`0006`)** | Live verified on Neon | `alembic upgrade head`, `SELECT 1` sync/async (`test_db_connection.py` + live `/health/ready`) |
| **Dataset Validation & Idempotent Seeder** | Live verified on Neon | `120` restaurants, `3,000` dishes, `46` concepts, `6` cities (`0` quarantined) |
| **46-Concept Ontology, Guard A, QueryIntent & Search RRF (`k=60`)** | Live verified on Vercel + Neon | Zero alias collisions, `GD1–GD8`, `RS1`, `B5`, `Q1–Q10`, `E11`, `EXPLAIN` index plans, bounded SQL count, zero injection text (`R007` live checked) |
| **120-Query Search Benchmark (`A–E`)** | Reproduced on Neon + Gemini | `0` policy violations; Run D `Recall@5` = `92.9%` dev (`26/28`) / `89.3%` holdout (`25/28`); Run E char-vectors rejected (`+0.0pp`) |
| **Row-Locked Cart, Preview, Single-Use Confirmation, Orders, Cancel & Simulator** | Live verified on Vercel + Neon | `GET/POST /api/cart*`, `POST/GET /api/orders*`, `K1–K3`, `X1–X8` (20-parallel atomicity), `>₹2,000` ack, `O1–O3`, `AP1`, `SIM1` restart catch-up |
| **Remote Streamable HTTP `/mcp` (`mcp==1.30.0`, 8 Tools)** | Live verified on Vercel `/mcp` | `stateless_http=True`, Bearer + Origin + rate limit (`M1–M5`), official `ClientSession` 8/8 tool flow verified against `https://twiggy-genie-blush-chi.vercel.app/mcp` |
| **Genie Agent Orchestrator, SSE & Persistence (`/api/chat`)** | Implemented & tested on Neon | `0003_phase7_chat` persistence, `message_id` dedupe, multi-turn edits, `"yes, but..."`/`"don't order yet"`, `>₹2,000` 2-step ack, `S5` restaurant check, `GD2`/`RS1`/`C1–C8`, `LLM_UNAVAILABLE` fallback & rate caps |
| **Auth, Sessions/CSRF, Eval Token, Profiles, Addresses, MCP Tokens** | Implemented & tested on Neon | `POST /api/eval/token`, `POST /api/signup` (concurrent 409), `login`, `logout`, `GET/PATCH /api/me`, `/api/addresses` (preview revocation), `/api/tokens`, Postgres rate limits |
| **Policy (`policy.py`), ETA (`eta.py`), Menus** | Implemented & tested on Neon | `D1–D7`, `T1–T7`, `F1–F4`, `B1–B8`, `S1`, `E1–E4`, `M1`, `M2`, `X4`, SQL-vs-Python parity |
| **Gemini Primary/Fallback Adapter** | Implemented & tested | `gemini-3.5-flash-lite` primary, `gemini-3.1-flash-lite` fallback (`3/3` unit + live failover on `429`/`503`) |
| **React Frontend (`S01–S21`), 46 Images, Voice/Memory/Group/Weather/Extras** | Implemented & tested locally | `46/46` reviewed dish WebPs (`scripts/check_images.py`), `S01–S21` Vite build + Playwright E2E + `@axe-core/playwright` (`0` violations), 2-context group flow, IST/Open-Meteo suggestions, Favourites/Recent Searches/Saved Meals/Notices & `manifest.webmanifest` |

---

## Local Setup & Commands

### 1. Environment Variables
Copy `.env.example` to `.env` (and `backend/.env.example` to `backend/.env`) and populate credentials in local secret files only (never commit `.env`):
- `DATABASE_URL` — Neon pooled runtime connection string (`-pooler`)
- `DATABASE_URL_UNPOOLED` — Neon direct connection string (used by Alembic)
- `GEMINI_API_KEY_PRIMARY`, `GEMINI_API_KEY_FALLBACK` — Google AI Studio keys

### 2. Install Backend Dependencies
```powershell
python -m pip install -r backend/requirements-dev.txt
```

### 3. Run Migrations & Idempotent Dataset Seed
```powershell
Push-Location backend
python -m alembic upgrade head
Pop-Location
python scripts/seed_database.py
```

### 4. Run Tests & Search Benchmark
```powershell
python -m pytest backend/tests/ -v
python scripts/benchmark_search.py --report reports/search_benchmark.json
```

### 5. Build Frontend & Run Local App Server
```powershell
cd frontend
npm install
npm run build
cd ..
uvicorn app.main:app --app-dir backend --reload --port 8000 --loop app.main:selector_loop_factory
```
For frontend hot-reload dev (`http://localhost:5173` proxying `/api`, `/mcp`, `/health` to `:8000`), run `cd frontend && npm run dev`.
### 6. Verified Evaluation Metrics (`scripts/run_evals.py`, `scripts/benchmark_search.py`)
- **Official 40 Intents (`dataset/intents.json`):** `40/40` (**100.0%**) pass rate, `0` policy/injection violations (`reports/eval_report.json`)
- **Unseen Adversarial / Multilingual Edge Set (`UNSEEN_18`):** `18/18` (**100.0%**) pass rate, `0` violations
- **Internal MCP Rehearsal (`H01–H15` over `/mcp`):** `15/15` passed
- **Tool Calls & Cost (`58` chat intents):** `42` total tool calls (**0.72** avg tool calls/intent), `7` Gemini Flash-Lite LLM calls (`9,956` total tokens, `$0.00` free-tier billed), `p50 = 3,523.0 ms`, `p95 = 7,828.0 ms`
- **120-Query Search Benchmark (`A–E`):** Run D `Recall@5` = **92.9%** dev (`26/28`) / **89.3%** holdout (`25/28`), `0` violations; char-vector Run E (`+0.0pp`) rejected (`reports/search_benchmark.json`)
- **Live Vercel End-to-End Smoke (`https://twiggy-genie-blush-chi.vercel.app`):** **6/6 checks passed** including Neon `SELECT 1`, SPA + `masala-dosa.webp`, `/api/eval/token`, `R007` injection guard, cart/preview/order/cancel, `/api/suggestions`, `/api/groups`, `/api/chat` SSE, and `8/8` MCP Streamable HTTP tools (`reports/smoke_live.json`)

---

## Evaluator Token Contract (`POST /api/eval/token`)

```json
POST /api/eval/token
{
  "diet": "veg",
  "allergens": ["peanut"],
  "city": "Bengaluru",
  "budget": 500
}
```
Returns `200 {"token": "<bearer_token>"}` backed by a fresh persisted user/profile with city-centre coordinates (`"city-centre estimate"` ETA basis).

---

## Honest Current Limitations & Deployment Operations
- Full `S01–S21` React + Vite frontend (`frontend/`), **46/46** reviewed dish WebP assets mapped to `3,000` dishes (`frontend/public/images/`), **G1–G3** SSE traces/memory/tracking, **Hinglish** & tested **Tamil-English (`Q4`)**, **Voice (`V1–V4`)**, **Group Ordering (`/groups`, `/g/:invite`)**, **IST Meal + Open-Meteo Context Suggestions (`/suggestions`)**, and **Agreed Extras** (**Favourites**, **Recent Searches**, **Saved Meals**, **Restaurant Compare**, **Persisted Activity Notices**, **`require_app_approval`**, static **`manifest.webmanifest` + offline write guards**) are implemented and verified locally.
- **Optional ChatGPT OAuth 2.1 (`M8`/`REQ-X7`)** is not enabled (kept disabled pending eligible ChatGPT Business/Enterprise/Edu workspace admin approval; required MCP bearer auth on `/mcp` is preserved intact).
- Reproducible `scripts/run_evals.py` (`40/40` official intents, `18/18` unseen intents, `15/15` `/mcp` hidden-test rehearsal, `0` violations) and Phase 13 security/concurrency hardening ([`docs/PHASE13_EVAL_AND_HARDENING.md`](docs/PHASE13_EVAL_AND_HARDENING.md)) are verified locally.
- **Deployment & Live Walkthrough Kit:** Production entrypoints ([`api/index.py`](api/index.py), [`vercel.json`](vercel.json), [`render.yaml`](render.yaml)), live smoke verifier ([`scripts/smoke_live.py`](scripts/smoke_live.py)), safe demo reset ([`scripts/demo_reset.py`](scripts/demo_reset.py)), [`docs/DEPLOYMENT.md`](docs/DEPLOYMENT.md), and 20-minute AI walkthrough sheet ([`docs/WALKTHROUGH.md`](docs/WALKTHROUGH.md)) are live and verified at `https://twiggy-genie-blush-chi.vercel.app` (`6/6` smoke checks + live browser UI + `8/8` MCP tools). Keep the Vercel + Neon deployment active through **31 January 2027**.
