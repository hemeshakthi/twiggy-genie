# Twiggy Genie

AI-first food commerce platform exposing three integrated surfaces over one PostgreSQL database and one deterministic policy/transaction layer:

1. **Twiggy Commerce API (`/api/*`)** — Auth, profiles, saved addresses, restaurant & dish search, menus, carts, order preview/confirmation, simulated lifecycle tracking, preference memory, and group ordering.
2. **Twiggy MCP Server (`/mcp`)** — Stateless Streamable HTTP MCP endpoint with 8 typed tools and per-user bearer auth *(Phase 6)*.
3. **Twiggy Genie Web App (`/`)** — Responsive React + TypeScript + Vite UI with conversational ordering, voice, Hinglish, and 46-concept food photography *(Phases 7–11)*.

---

## Current Build Status (Phase 7 Exit Gate Reached — Full Backend Verified)

| Component | Status | Verification |
|---|---|---|
| **Neon PostgreSQL + Alembic (`0001`–`0003`)** | Implemented & tested on Neon | `alembic upgrade head`, `SELECT 1` sync/async (`27/27` pytest cases passing) |
| **Dataset Validation & Idempotent Seeder** | Implemented & tested on Neon | `120` restaurants, `3,000` dishes, `46` concepts, `6` cities (`0` quarantined) |
| **46-Concept Ontology, Guard A, QueryIntent & Search RRF (`k=60`)** | Implemented & tested on Neon | Zero alias collisions, `GD1–GD8`, `RS1`, `B5`, `Q1–Q10`, `E11`, `EXPLAIN` index plans, bounded SQL count, zero injection text |
| **120-Query Search Benchmark (`A–E`)** | Reproduced on Neon + Gemini | `0` policy violations; Run D `Recall@5` = `92.9%` dev (`26/28`) / `89.3%` holdout (`25/28`); Run E char-vectors rejected (`+0.0pp`) |
| **Row-Locked Cart, Preview, Single-Use Confirmation, Orders, Cancel & Simulator** | Implemented & tested on Neon | `GET/POST /api/cart*`, `POST/GET /api/orders*`, `K1–K3`, `X1–X8` (20-parallel atomicity), `>₹2,000` ack, `O1–O3`, `AP1`, `SIM1` restart catch-up |
| **Remote Streamable HTTP `/mcp` (`mcp==1.30.0`, 8 Tools)** | Implemented & protocol tested | `stateless_http=True`, direct ASGI `/mcp` (no `307`), Bearer + Origin + rate limit (`M1–M5`), full `ClientSession` flow + `docs/MCP.md`; public HTTPS client verification pending Phase 14 deploy |
| **Genie Agent Orchestrator, SSE & Persistence (`/api/chat`)** | Implemented & tested on Neon | `0003_phase7_chat` persistence, `message_id` dedupe, multi-turn edits, `"yes, but..."`/`"don't order yet"`, `>₹2,000` 2-step ack, `S5` restaurant check, `GD2`/`RS1`/`C1–C8`, `LLM_UNAVAILABLE` fallback & rate caps |
| **Auth, Sessions/CSRF, Eval Token, Profiles, Addresses, MCP Tokens** | Implemented & tested on Neon | `POST /api/eval/token`, `POST /api/signup` (concurrent 409), `login`, `logout`, `GET/PATCH /api/me`, `/api/addresses` (preview revocation), `/api/tokens`, Postgres rate limits |
| **Policy (`policy.py`), ETA (`eta.py`), Menus** | Implemented & tested on Neon | `D1–D7`, `T1–T7`, `F1–F4`, `B1–B8`, `S1`, `E1–E4`, `M1`, `M2`, `X4`, SQL-vs-Python parity |
| **Gemini Primary/Fallback Adapter** | Implemented & tested | `gemini-3.5-flash-lite` primary, `gemini-3.1-flash-lite` fallback (`3/3` unit + live failover on `429`/`503`) |
| **React Frontend (`S01–S21`), 46 Images, Voice/Memory/Group/Extras, Public Deploy** | Scheduled Phases 8–14 | Frozen specs in `docs/` |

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
Health checks: `GET /health/live` and `GET /health/ready`.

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

## Honest Current Limitations
- Full `S01–S21` React + Vite frontend (`frontend/`), **G1** correlated Genie SSE tool traces, **G2** derived preference memory (`>= 3` similar real orders with delete/clear & live revalidation), **G3** reconnect-safe live SSE order tracking (`/api/orders/{id}/events`), **Hinglish** understanding/replies, and **Voice** (`V1–V4` PTT STT, editable transcript, TTS barge-in, fallback) are implemented and verified locally.
- Food photography manifest maps `3,000/3,000` dish IDs across `46` base concepts with clean monogram placeholders in the UI (`0 / 46` generated images present; held pending Antigravity `image-generator` capacity return).
- Group ordering (`BG`), Open-Meteo weather layer (`BW`), saved meals/favourites/persisted notices, final eval harness (`M6`), and public Vercel production deployment are scheduled in **Phases 11–14**.
