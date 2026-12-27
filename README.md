# Twiggy Genie

AI-first food discovery and ordering platform combining three synchronized surfaces over a single Neon PostgreSQL database and shared policy/transaction engine:

1. **Twiggy Commerce API (`/api/*`)** — Authentication, dietary/allergen profiles, saved addresses, search & filtering, menus, row-locked carts, order preview/confirmation, simulated lifecycle tracking, preference memory, group ordering, and time/weather suggestions.
2. **Twiggy MCP Server (`/mcp`)** — Stateless Streamable HTTP MCP server exposing 8 typed tools with per-user bearer authentication.
3. **Twiggy Genie Web App (`/`)** — Responsive React + TypeScript + Vite interface with conversational ordering, voice input/output, Hinglish/Tamil-English understanding, food photography across 46 dish concepts, group ordering, and live SSE order tracking.

> **Live Deployment:** `https://twiggy-genie-blush-chi.vercel.app`

---

## System Highlights

| Component | Summary | Verification |
|---|---|---|
| **Database & Migrations** | Neon PostgreSQL with Alembic migrations (`0001`–`0006`) and idempotent seeding (`120` restaurants, `3,000` dishes, `46` concepts, `6` cities) | Verified on Neon (`SELECT 1` health checks + seed count validation) |
| **Search & 46-Concept Ontology** | SQL hard filtering (diet, Jain, allergens, open flag, price, rating, ETA), exact/alias/FTS/`pg_trgm` RRF (`k=60`), and closed-list semantic disambiguation | Zero policy/injection leaks (`R007`..`R118` quarantined); Run D `Recall@5` = `92.9%` dev / `89.3%` holdout |
| **Cart, Preview & Orders** | `SELECT ... FOR UPDATE` row locking, SHA-256 `snapshot_hash` previews, single-use confirmation IDs, `>₹2,000` double acknowledgement, safe cancellation, and catch-up lifecycle simulator | 20-parallel & 10-parallel concurrency soak tested (`1` order created cleanly, duplicates rejected) |
| **Remote Streamable HTTP `/mcp`** | `mcp==1.30.0` exposing `search_restaurants`, `get_menu`, `add_to_cart`, `view_cart`, `preview_order`, `place_order`, `track_order`, and `cancel_order` | All `8/8` tools verified live against `https://twiggy-genie-blush-chi.vercel.app/mcp` |
| **Genie Conversational Agent** | Streaming SSE replies with tool traces, multi-turn quantity/swap edits, clarifying questions, order-level restrictions, and `gemini-3.5-flash-lite` / `gemini-3.1-flash-lite` failover | Verified deterministic fallback on LLM outages and strict server-side guardrails |
| **Frontend, Images & Bonus Features** | React 19 SPA with 46 reviewed dish WebPs, speech-to-text/TTS barge-in, Hinglish/Tamil-English, expiring-link group orders, IST/Open-Meteo suggestions, favourites, saved meals & notices | Vite build, Playwright E2E + Axe (`0` severe violations), and live Chromium UI verified |

---

## Local Setup & Commands

### 1. Environment Variables
Copy `.env.example` to `.env` (and `backend/.env.example` to `backend/.env`) and set local values (never commit `.env`):
- `DATABASE_URL` — Neon pooled runtime connection string (`-pooler`)
- `DATABASE_URL_UNPOOLED` — Neon direct connection string (used by Alembic)
- `GEMINI_API_KEY_PRIMARY`, `GEMINI_API_KEY_FALLBACK` — Google AI Studio keys

### 2. Install Backend Dependencies
```powershell
python -m pip install -r backend/requirements-dev.txt
```

### 3. Run Migrations & Seed Dataset
```powershell
Push-Location backend
python -m alembic upgrade head
Pop-Location
python scripts/seed_database.py
```

### 4. Run Tests, Search Benchmark & Live Smoke Suite
```powershell
python -m pytest backend/tests/ -v
python scripts/benchmark_search.py --report reports/search_benchmark.json
python scripts/run_evals.py --report reports/eval_report.json
python scripts/smoke_live.py --base-url https://twiggy-genie-blush-chi.vercel.app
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
Health endpoints: `GET /health/live` and `GET /health/ready`.

---

## Evaluation Metrics (`scripts/run_evals.py`, `scripts/benchmark_search.py`)

- **Official 40 Intents (`dataset/intents.json`):** `40/40` (**100.0%**) pass rate, `0` policy or injection violations ([`reports/eval_report.json`](reports/eval_report.json))
- **Unseen Adversarial / Multilingual Edge Set (`18` intents):** `18/18` (**100.0%**) pass rate, `0` violations
- **Internal MCP Rehearsal (`15` tasks over `/mcp`):** `15/15` passed
- **Tool Calls & Cost (`58` chat intents):** `42` total tool calls (**0.72** average tool calls/intent), `7` Gemini Flash-Lite LLM calls (`9,956` total tokens, `$0.00` free tier), `p50 = 3,523.0 ms`, `p95 = 7,828.0 ms`
- **120-Query Search Benchmark (`A–E`):** Run D `Recall@5` = **92.9%** dev (`26/28`) / **89.3%** holdout (`25/28`), `0` violations ([`reports/search_benchmark.json`](reports/search_benchmark.json))
- **Live Production Smoke (`https://twiggy-genie-blush-chi.vercel.app`):** **6/6** checks passed end-to-end (`health`, `SPA/WebP`, `/api/eval/token` + `R007` safety, web commerce + suggestions + groups, `/api/chat` SSE, and `8/8` MCP Streamable HTTP tools; [`reports/smoke_live.json`](reports/smoke_live.json))

---

## Evaluator Token & MCP Contract (`POST /api/eval/token`)

Mint a fresh isolated bearer token scoped to the provided dietary/allergen profile:

```json
POST /api/eval/token
{
  "diet": "veg",
  "allergens": ["peanut"],
  "city": "Bengaluru",
  "budget": 500
}
```

Returns `200 {"token": "<bearer_token>"}` backed by a persisted user with city-centre coordinates (`"city-centre estimate"` ETA basis). Pass `Authorization: Bearer <token>` to `/mcp` (Streamable HTTP) or `/api/*` endpoints. See [`docs/MCP.md`](docs/MCP.md) and [`docs/DEPLOYMENT.md`](docs/DEPLOYMENT.md) for tool schemas and hosting details.
