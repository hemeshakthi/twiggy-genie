# Twiggy Genie

AI-first food commerce platform exposing three integrated surfaces over one PostgreSQL database and one deterministic policy/transaction layer:

1. **Twiggy Commerce API (`/api/*`)** — Auth, profiles, saved addresses, restaurant & dish search, menus, carts, order preview/confirmation, simulated lifecycle tracking, preference memory, and group ordering.
2. **Twiggy MCP Server (`/mcp`)** — Stateless Streamable HTTP MCP endpoint with 8 typed tools and per-user bearer auth *(Phase 6)*.
3. **Twiggy Genie Web App (`/`)** — Responsive React + TypeScript + Vite UI with conversational ordering, voice, Hinglish, and 46-concept food photography *(Phases 7–11)*.

---

## Current Build Status (Phase 3 Exit Gate Passed)

| Component | Status | Verification |
|---|---|---|
| **Neon PostgreSQL + Alembic (`0001_phase3_foundation`)** | Implemented & tested on Neon | `alembic upgrade head`, `SELECT 1` sync/async (`13/13` tests passing) |
| **Dataset Validation & Idempotent Seeder** | Implemented & tested on Neon | `120` restaurants, `3,000` dishes, `46` concepts, `6` cities (`0` quarantined) |
| **Auth, Sessions/CSRF, Eval Token, Profiles, Addresses, MCP Tokens** | Implemented & tested on Neon | `POST /api/eval/token`, `POST /api/signup` (concurrent 409), `login`, `logout`, `GET/PATCH /api/me`, `/api/addresses`, `/api/tokens`, Postgres rate limits |
| **Policy (`policy.py`), ETA (`eta.py`), Foundation Search & Menus** | Implemented & tested on Neon | `D1–D7`, `T1`, `T3`, `T6`, `T7`, `F1–F4`, `B1`, `S1`, `E1`, `E2`, `E4`, `M1`, `M2`, `X4`, SQL-vs-Python parity |
| **Gemini Primary/Fallback Adapter** | Implemented & tested | `gemini-3.5-flash-lite` primary, `gemini-3.1-flash-lite` fallback (`3/3` unit + live smoke) |
| **Search Benchmark (`A–F`), Cart/Orders/Simulator, `/mcp`, Genie, Frontend, 46 Images** | Scheduled Phases 4–14 | Frozen specs in `docs/` |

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

### 4. Run Tests
```powershell
python -m pytest backend/tests/ -v
```

### 5. Run Local API Server
```powershell
uvicorn app.main:app --app-dir backend --reload --port 8000
```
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
- Cart, order preview/placement, order simulator, `/mcp`, Genie chat UI, frontend screens `S01–S21`, 46 food photographs, and public deployment are not yet implemented (scheduled in Phases 4–14).
- Food photography manifest maps `3,000/3,000` dish IDs across `46` base concepts, with `0` generated/reviewed image files present until Phase 9.
