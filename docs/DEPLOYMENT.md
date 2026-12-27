# Twiggy Genie — Production Deployment & Operations Guide

## 1. Hosting Architecture Overview

| Layer | Primary Target | Fallback Target | Notes |
|---|---|---|---|
| **Frontend (React + TypeScript + Vite)** | **Vercel** (`frontend/dist` static output) | Single-host `api.index:app` (`render.yaml`) | Served from root `/`, SPA rewrite to `/index.html`, `/images/web/*.webp` static dish assets |
| **Backend Commerce API & MCP (`/api/*`, `/mcp`, `/health/*`)** | **Vercel Python Function** (`api/index.py`, `vercel.json`) | **Render Web Service** (`render.yaml`) | Stateless `mcp.server.fastmcp.FastMCP(..., stateless_http=True)` + serverless lifespan fallback + SQLAlchemy `NullPool` when `VERCEL=1` |
| **Database** | **Neon PostgreSQL** (`withered-pond-65275481`, `org-long-wind-90930792`) | Same Neon PostgreSQL | Migrations `0001`–`0006` applied; runtime uses pooled `-pooler` `DATABASE_URL`, Alembic uses `DATABASE_URL_UNPOOLED` |
| **AI & Weather** | **Gemini (`gemini-3.5-flash-lite` / `gemini-3.1-flash-lite`) + Open-Meteo** | Deterministic parser / time-only fallback | Zero secret values in code/Git; fallback provider/API key switches automatically on `429`/`503`/timeout |

### Continuity Commitment
The competition brief requires the deployed live application and public GitHub repository (`https://github.com/hemeshakthi/twiggy-genie`) to remain continuously accessible without manual intervention through **31 January 2027**.

---

## 2. Environment Variables (Set in Hosting Dashboard Only)

Never commit `.env`, API keys, or connection strings into Git. Configure these variables in **Vercel Project Settings -> Environment Variables** (or Render Environment):

| Variable | Required | Purpose |
|---|---|---|
| `DATABASE_URL` | **Yes** | Neon pooled runtime URL (`postgresql+asyncpg://...` or `postgresql://...` — normalized automatically by `normalize_postgres_url()`) |
| `DATABASE_URL_UNPOOLED` | Migration / ops | Neon direct (non-pooler) URL for Alembic migrations |
| `GEMINI_API_KEY_PRIMARY` | **Yes** | Primary Google AI Studio key |
| `GEMINI_API_KEY_FALLBACK` | **Yes** | Fallback Google AI Studio key on quota/transient errors |
| `ENVIRONMENT` | Auto (`production` on Vercel) | Enables HTTPS `Secure` cookies and disables dev MCP Inspector origins |
| `COOKIE_SECURE` | Auto (`true` on Vercel) | Ensures `__Host`/HttpOnly session + CSRF cookies carry `Secure` over HTTPS |
| `WEATHER_PROVIDER` | Optional (`open_meteo`) | Enables real weather suggestions (`CC BY 4.0` Open-Meteo); falls back cleanly to IST time-only if disabled/offline |
| `STRICT_HOURS_ENFORCEMENT` | Optional (`false`) | Always enforces `is_open=false` while preserving `hours_warning` UX |

---

## 3. Vercel Deployment Steps (Primary Target)

Repository deployment configuration is already committed at repo root:
- [`vercel.json`](../vercel.json): Builds `frontend/dist`, bundles `backend/**` into [`api/index.py`](../api/index.py) (`maxDuration: 60`), routes `/api/*`, `/mcp`, `/mcp/*`, and `/health/*` to FastAPI/MCP, and rewrites client SPA routes to `/index.html`.
- [`requirements.txt`](../requirements.txt): Points Vercel Python builder to `-r backend/requirements.txt`.
- [`backend/app/core/config.py`](../backend/app/core/config.py): Auto-detects `VERCEL`, `VERCEL_ENV`, `VERCEL_URL`, and `VERCEL_PROJECT_PRODUCTION_URL` so `app_base_url`, `cookie_secure`, and `cors_origin_list` work immediately on the assigned `.vercel.app` domain.

### Setup Steps
1. Open Vercel Dashboard -> **Add New Project** -> Import public GitHub repository `hemeshakthi/twiggy-genie` (`main` branch).
2. Keep Root Directory as `.` (repo root) so Vercel reads `vercel.json`.
3. Add the required Environment Variables (`DATABASE_URL`, `DATABASE_URL_UNPOOLED`, `GEMINI_API_KEY_PRIMARY`, `GEMINI_API_KEY_FALLBACK`).
4. Click **Deploy**.
5. Immediately after Vercel outputs the production URL (for example `https://twiggy-genie.vercel.app`), run the end-to-end live verification suite against it:
   ```powershell
   python scripts/smoke_live.py --base-url https://<your-live-domain> --out reports/smoke_live.json
   ```
6. Clean up any temporary smoke accounts created during verification:
   ```powershell
   python scripts/demo_reset.py
   ```

---

## 4. Render Fallback Deployment (`render.yaml`)

Switch the backend (or single-host app) to Render if post-deploy verification reveals any Vercel Python runtime issue, cold-start latency spike, or `60s` streaming constraint on `/api/chat` or `/api/orders/{id}/events`:
1. In Render Dashboard -> **New -> Blueprint** -> connect `hemeshakthi/twiggy-genie` using [`render.yaml`](../render.yaml).
2. Render keeps the exact same **Neon PostgreSQL (`withered-pond-65275481`)** database (`DATABASE_URL` marked `sync: false` in `render.yaml`) and builds `frontend/dist` + runs:
   `uvicorn api.index:app --host 0.0.0.0 --port $PORT`
3. Verify `/health/ready` (`SELECT 1`) turns green and run `python scripts/smoke_live.py --base-url https://<your-render-url>`.

---

## 5. Rollback & Incident Runbook

- **Database rollback:** Never drop production data during an incident. Application code upgrades are backward-compatible with `0006_phase12_extras`; if rolling back code, revert to the last known green commit (`git revert <sha>`) or click **Rollback** in Vercel/Render.
- **LLM quota exhaustion:** Deterministic search, browsing, cart, preview, confirmation, order placement, cancellation, tracking, and MCP 8-tool flows operate **100% independently of Gemini** (`orchestrator.py` + `llm_adapter.py` fall back cleanly to deterministic parsing / honest `LLM_UNAVAILABLE` messaging).
- **Order lifecycle progression without background workers:** Both REST `GET /api/orders*` and MCP `track_order` call persistent catch-up (`simulator.py`) driven by stored database due timestamps, so serverless idle windows never freeze active orders.
- **Pre-Submission Portal Check:** Confirm the active deadline shown in the portal (`27 Dec, 11:59 PM IST` vs older `26 Dec` wording) and lock both the public GitHub URL and verified live HTTPS URL only after `scripts/smoke_live.py` passes cleanly.
