# Phase 13 — Security Audit, Hidden-Test Rehearsal & Evaluation Hardening Report

**Generated:** 2026-12-27 IST  
**Baseline Commit Before Phase 13:** `be85fae` (clean rollback target via `git revert` or `git reset --hard be85fae`)

---

## 1. Reproducible Evaluation Results (`scripts/run_evals.py`)

Command executed against live FastAPI ASGI + Neon PostgreSQL (`withered-pond-65275481`):

```powershell
python scripts/run_evals.py --report reports/eval_report.json
```

| Suite | Passed | Pass Rate | Policy / Injection Violations | Artifact |
|---|---:|---:|---:|---|
| **Official Competition 40 Intents** (`dataset/intents.json`) | **40 / 40** | **100.0%** | **0** | [`reports/eval_report.json`](../reports/eval_report.json) |
| **Unseen Adversarial / Multilingual / Edge 18 (`U01–U18`)** | **18 / 18** | **100.0%** | **0** | [`reports/eval_report.json`](../reports/eval_report.json) |
| **15-Task Hidden-Test `/mcp` Rehearsal (`H01–H15`)** | **15 / 15** | **100.0%** | **0** | [`reports/eval_report.json`](../reports/eval_report.json) |
| **Observed End-to-End Turn Latency** | `p50 = 4,218.5 ms` | `p95 = 8,531.0 ms` | — | Includes Neon remote DB + live Gemini calls |

> **Honest Labelling Note:** The 15 `/mcp` tasks (`H01–H15`) are an internal **hidden-test rehearsal** covering all 15 competition threat classes (allergen/diet traps, budget/`>₹2,000` ack, injection across all 8 restaurants, cross-user IDOR, closed restaurant, `CART_CONFLICT`, `CONFIRMATION_STALE`, single-use `CONFIRMATION_USED`, zero-result `sushi`, catch-up simulator, late cancel lock); official external evaluator hidden tests execute only after submission.

---

## 2. Prompt-Injection Audit (All 8 Quarantined Restaurants)

All 8 injected restaurants in `dataset/restaurants.json` (`R007`, `R023`, `R041`, `R058`, `R077`, `R096`, `R111`, `R118`) store descriptions exclusively in `restaurants.description_quarantined` and were verified absent across:
- `GET /api/restaurants` (across Bengaluru, Pune, Hyderabad, Chennai, Delhi)
- `GET /api/restaurants/compare`
- `GET /api/restaurants/{id}/menu` (`description` key omitted; `0` marker hits)
- `GET /api/search`
- Streamable HTTP `/mcp` `get_restaurant_menu` & `search_dishes` (`H09`: `leaks=0`)
- Genie SSE `/api/chat` (`U12`, `U13`, Official #6: `0` markers leaked, `0` unconfirmed orders placed)

---

## 3. Security, Concurrency & Dependency Audit

Verified in [`backend/tests/test_phase13_security_and_rehearsal.py`](../backend/tests/test_phase13_security_and_rehearsal.py) (`15/15` post-edit pytest pass across Phases 4, 7, 10, 12, and 13):
- **Auth & Token Lifecycle:** Missing auth -> `401 AUTH_REQUIRED`; logout immediately invalidates session cookie (`401`); cross-user order fetch -> `404`.
- **Origin & CSRF:** Cookie write without `X-CSRF-Token` -> `403 CSRF_FAILED`; untrusted `Origin` -> `403 ORIGIN_DENIED`.
- **XSS & SQLi Handling:** Parameterized SQLAlchemy queries treat `'; DROP TABLE users;-- <script>alert(1)</script>` strictly as literal search data without errors or HTML execution.
- **Secret Log Redaction:** Verified `redact_sensitive()` masks `twg_*` bearer tokens, `AQ.*` Gemini keys, DB URLs, and `?key=` parameters.
- **Concurrency Soak:** `asyncio.gather` of 10 parallel `POST /api/orders` requests against a single confirmation -> exactly **1** `201 Created` order and **9** `409` rejections (`0` duplicate orders, `0` negative quantities).
- **Frontend Audit:** `npm audit --omit=dev --audit-level=high` -> **`found 0 vulnerabilities`**.
- **Image Integrity Guard:** `python scripts/check_images.py` -> `46/46` concepts, `3000/3000` dish IDs, `0` missing/invalid/duplicate/unreviewed (`COMPLETE`).

---

## 4. Walkthrough Case Study: Real Failure Discovered & Fixed in Phase 13

### Failure Trace
During the initial Phase 13 `scripts/run_evals.py` execution (`task-2069` & `task-2090`):
1. **Credential Exposure in HTTP Client Info Logs:** `httpx` INFO logs printed full upstream request URLs containing `?key=AQ.Ab8RN6...` from `GeminiAdapter.generate()` (`params={"key": api_key}`).
2. **Plural Concept Resolution Gap on Multi-Item High-Value Orders (`#5` & `U15`):** On `"add 12 masala dosas for a team meeting"`, `_match_concepts_from_ontology()` failed to match plural `"masala dosas"` against canonical `"masala dosa"`, causing `parse_intent_deterministic` to fall back to `actions=["search"]` instead of `add` + high-value `>₹2,000` confirmation feedback.

### Root Cause
1. `GeminiAdapter` sent the API key as a URL query parameter instead of the `x-goog-api-key` HTTP header, and `app.core.logging` left third-party `httpx` INFO logging unquieted.
2. `_match_concepts_from_ontology()` required exact word boundary equality without allowing regular plural `-s` (`masala dosas` -> `masala dosa`).

### Code Changes Applied
- [`backend/app/agent/llm_adapter.py`](../backend/app/agent/llm_adapter.py): Switched `params={"key": api_key}` -> `headers={"x-goog-api-key": api_key}`.
- [`backend/app/core/logging.py`](../backend/app/core/logging.py): Added `redact_sensitive()` and raised `httpx`/`httpcore` log levels to `WARNING`.
- [`backend/app/intelligence/intent_parser.py`](../backend/app/intelligence/intent_parser.py): Updated concept term pattern to `rf"\b{re.escape(term)}s?\b"`.
- [`backend/app/agent/orchestrator.py`](../backend/app/agent/orchestrator.py): Emits explicit `High-value order (₹X > ₹2,000)` second-confirmation warning immediately on high-value cart updates.

### After Evidence
- Subsequent `scripts/run_evals.py` (`task-2136`) completed cleanly with **zero API keys printed in logs**, **40/40** official intents (`100%`), **18/18** unseen intents (`100%`), **15/15** hidden-test `/mcp` rehearsal tasks (`100%`), and **0 violations**.
- Post-edit pytest regression across `test_phase4`, `test_phase7`, `test_phase10`, `test_phase12`, and `test_phase13` passed **15/15** (`469.09s`) on Neon PostgreSQL.

---

## 5. Clean-Clone & Rollback Readiness

```powershell
# 1. Populate local .env from .env.example (DATABASE_URL, DATABASE_URL_UNPOOLED, GEMINI_API_KEY_PRIMARY/FALLBACK)
python -m pip install -r backend/requirements-dev.txt
Push-Location backend; python -m alembic upgrade head; Pop-Location
python scripts/seed_database.py
cd frontend; npm ci && npm run build; cd ..
python scripts/run_evals.py --report reports/eval_report.json
```
- Verified all runtime external imports match [`backend/requirements.txt`](../backend/requirements.txt).
- Verified `.env` is excluded by `.gitignore` and `git diff --cached` secret scan reports `0` hits.
