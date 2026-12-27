# Twiggy Genie — 20-Minute AI Walkthrough & Demo Run Sheet

**Evaluator Context:** Round 2 weighting is **50% working live project + 50% 20-minute AI walkthrough** covering architecture, every line shipped, guardrails, real bugs solved, and live proof on the deployed URL.

## 3-Line Competition Submission Blurb (Copy-Ready)
> **Twiggy Genie** is an AI-first food ordering platform unifying a deterministic FastAPI commerce backend, a stateless Streamable HTTP MCP server (8 typed tools), and a React/Vite web app over one Neon PostgreSQL database. Dietary, Jain, allergen, closed-restaurant, budget, and single-use confirmation guardrails are enforced strictly server-side with row-level locking, prompt-injection quarantine, and Gemini primary/fallback quota protection. Built with a 46-concept culinary ontology (`0` policy violations across `120` restaurants / `3,000` dishes), live order-tracking SSE, Hinglish/Tamil-English/voice support, group ordering, and time/weather suggestions.

---

## Pre-Demo Reset Command
Run safely before presenting (deletes ONLY disposable `demo-%@twiggy.app` accounts, never real users or evaluator runs):
```powershell
python scripts/demo_reset.py
```
Verify live health before screen sharing:
```powershell
python scripts/smoke_live.py --base-url https://<live-domain>
```

---

## Timed 20-Minute Walkthrough Outline

### 1. Problem Framing & Architecture Layers (00:00 – 02:30)
- **Show:** Repo overview, [`ARCHITECTURE.md`](../ARCHITECTURE.md), `/health/ready` (`SELECT 1` on Neon `withered-pond-65275481`).
- **Explain:** One PostgreSQL source of truth powering three synchronized surfaces:
  1. Deterministic Commerce REST API (`/api/*`)
  2. Official Streamable HTTP MCP server (`/mcp`, 8 typed tools, bearer auth)
  3. React + Vite Genie Web App (`/`)
- **Dataset facts:** `120` restaurants across `6` cities (`Bengaluru`, `Chennai`, `Delhi`, `Hyderabad`, `Mumbai`, `Pune`), `3,000` dishes mapped `100%` (`46/46` reviewed dish WebP images), `8` adversarial prompt-injection restaurants quarantined (`R007`, `R023`, `R041`, `R058`, `R077`, `R096`, `R111`, `R118`).

### 2. Auth, Per-User Isolation & Standard Commerce (02:30 – 05:30)
- **Demo:** Signup / Login -> Profile (`veg` + `peanut` allergy + Bengaluru + `₹600` budget) -> Search `"masala dosa"` -> Open Menu -> Notice eligible badges, zero peanut dishes, and zero leaked restaurant descriptions.
- **Show [`backend/app/api/eval.py`](../backend/app/api/eval.py):** Exact `POST /api/eval/token` contract returning `{"token": "..."}` with fresh isolated user + city-centre fallback (`"city-centre estimate"` ETA basis).
- **Explain Cart -> Preview -> Atomic Confirm (`orders`):** `SELECT ... FOR UPDATE` row locking (`cart_service.py`), SHA-256 `snapshot_hash` preview (`confirmation_service.py`), single-use confirmation consume preventing 20-parallel double-orders, and persistent catch-up order simulator (`simulator.py`) needing no background daemon on serverless Vercel.

### 3. Genie Conversational Ordering, G1–G3 & Guardrails (05:30 – 09:00)
- **Demo in Genie:**
  1. Natural multi-turn request: `"Find masala dosa under 250"` -> inspect live tool-trace timeline (`G1`, real `trace_id` + `duration_ms`).
  2. Edit mid-flow: `"Make it two"` -> `"Actually yes, but drop one"` / `"don't order yet"` guardrails.
  3. High-value order (`> ₹2,000`): Show mandatory 2-step explicit confirmation acknowledgement (`high_value`).
  4. Prompt-injection test on quarantined restaurant `R007`: Backend never queries or emits `restaurants.description` anywhere in REST, MCP, or LLM context.
- **Show `G2` Preference Memory & `G3` Live SSE:** `GET /api/orders/{id}/events` with `retry: 2000`, refresh browser -> order timeline reconnects cleanly from persisted events.

### 4. MCP Server (`/mcp`) & External Client Verification (09:00 – 12:00)
- **Show [`backend/app/mcp/tools.py`](../backend/app/mcp/tools.py) & [`backend/app/mcp/server.py`](../backend/app/mcp/server.py):**
  - Exact 8 tools: `search_restaurants`, `get_menu`, `add_to_cart`, `view_cart`, `preview_order`, `place_order`, `track_order`, `cancel_order`.
  - Mint `POST /api/eval/token` -> connect via Streamable HTTP `/mcp` with `Authorization: Bearer <token>`.
  - Highlight cross-user protection (`MCPAuthMiddleware`, Origin allowlist when `Origin` is sent, rate limits) and identical policy reuse across REST, Genie, and MCP.

### 5. Bonus Features & Agreed Extras Live (12:00 – 15:00)
- **Voice (`V1–V4`):** Tap mic -> editable transcript preview before submit -> spoken reply with typing/mic barge-in + honest browser unsupported fallback.
- **Hinglish (`Q2–Q3`) & Tamil-English (`Q4`):** e.g. `"2 masala dosa bhej do, peanut bilkul nahi, 500 ke andar"` or `"rendu masala dosa verkadalai vendam 400 kulla"`.
- **Group Ordering (`S15` + `EX4`):** Host creates group -> guest joins via expiring invite link with independent `jain` / `peanut` restrictions -> informational split only -> host places single atomic group order.
- **Context Suggestions (`S18`):** IST meal period (`breakfast`/`lunch`/`snacks`/`dinner`/`late-night`) + Open-Meteo `weather_cache` (`30 min` TTL) + persistent opt-out.
- **Extras (`EX1–EX9`):** Favourites, Recent Searches, Saved Meal Combos (revalidated on reload), Restaurant Compare, Persisted Activity Notices, `manifest.webmanifest` + offline write guard.

### 6. Engineering Deep Dive, Search Benchmark & Real Failure Walkthrough (15:00 – 18:30)
- **Search Benchmark ([`reports/search_benchmark.json`](../reports/search_benchmark.json)):** Explain why **SQL + curated 46-concept ontology + RRF (`k=60`) + Gemini closed-list `QueryIntent`** beats naive RAG (`0` policy violations; Run D `Recall@5` = `92.9%` dev / `89.3%` holdout) and why vector Run E (`+0.0pp`) was rejected by the `>= 5pp` gate.
- **Eval Rehearsal ([`reports/eval_report.json`](../reports/eval_report.json)):** `40/40` (`100.0%`) official intents, `18/18` (`100.0%`) unseen (`U01–U18`), `15/15` (`/mcp` rehearsal `H01–H15`), `0` violations, `p50=4218.5ms`, `p95=8531.0ms`.
- **Real Failure & Fix Story ([`docs/PHASE13_EVAL_AND_HARDENING.md`](PHASE13_EVAL_AND_HARDENING.md)):**
  1. **Security/Observability Fix:** `GeminiAdapter` passed `?key=` query string, leaking keys into `httpx` INFO logs -> moved to `x-goog-api-key` header + `httpx` log level `WARNING` + `redact_sensitive()` scrubber.
  2. **Deterministic Guard Fix:** Plural `"masala dosas"` missed exact singular concept token boundary and >₹2,000 confirmation needed immediate warning -> updated regex to `rf"\b{re.escape(term)}s?\b"` and added >₹2,000 preview prompt surfacing.

### 7. Fallback Demo Paths & Close (18:30 – 20:00)
- **If Gemini quota/network glitches live:** Show deterministic parsing + `LLM_UNAVAILABLE` graceful handling + verify REST/MCP commerce stays `100%` operational.
- **If Web Speech API unsupported in demo browser:** Switch cleanly to text + Hinglish/Tamil-English input and verify `V4` unsupported state card renders cleanly without blocking commerce.
- **If Open-Meteo is unreachable:** Show `weather_cache` / honest IST time-only suggestion fallback.

---

## 15 Likely Evaluator Technical Q&As

1. **Why generate a `confirmation_id` in the backend instead of letting the LLM pass a boolean `confirmed=true`?**
   Because LLMs can hallucinate confirmation or be prompt-injected; `preview_order` binds a SHA-256 `snapshot_hash` of the exact cart version, restaurant ID, items, server total, diet/allergen flags, and TTL (`confirmation_id`), and `place_order` consumes it atomically once via `UPDATE ... WHERE used_at IS NULL`.
2. **Why SQL + 46-concept ontology + `QueryIntent` instead of embeddings / RAG?**
   Dishes have no trusted prose descriptions (`8` restaurant descriptions contain deliberate prompt injections!), so chunking/RAG indexes adversarial text and hurts exact/allergen filtering. Run D achieves `92.9%` dev / `89.3%` holdout `Recall@5` with `0` policy leaks; char-trigram vector Run E scored `+0.0pp` and failed the `>=5pp` adoption gate.
3. **How do you prevent double-orders under concurrent clicks or retries?**
   `place_order` locks the cart row (`FOR UPDATE`), atomically marks `confirmations.used_at` where `used_at IS NULL`, honors `idempotency_key` deduplication, and returns `409` on replay/stale cart. Verified in `20`-parallel and `10`-parallel soak tests (`1` order created, all duplicates `409` or replayed cleanly).
4. **How do you defend against the 8 injected restaurant descriptions?**
   Defense in depth: `restaurants.description` is quarantined in ingestion checks (`seed_database.py` reports quarantine count cleanly), omitted from all SQL `SELECT` lists in search/menu/compare/MCP tools, and never fed into Gemini prompts. Verified `0` leaks across `R007..R118` in `test_phase13_security_and_rehearsal.py`.
5. **What happens if a restaurant is closed or opens outside published hours?**
   `is_open=false` is strictly enforced in search/cart/preview/order (`422 RESTAURANT_CLOSED`). Published hours outside window surface a clear `hours_warning` while honoring `STRICT_HOURS_ENFORCEMENT=false` unless toggled strict.
6. **How are the 3 restriction tiers (Profile, Order Override, Per-Dish Allergen) combined?**
   `policy.py` intersects restrictively only: `order_exclude_allergens` and stricter `order_diet_override` can *add* exclusions for a single order (e.g. `"no peanuts for this meal"`), never weaken the user's permanent profile diet (`jain` > `veg` > `eggetarian` > `nonveg`) or profile allergens.
7. **How does the order simulator work on Vercel serverless without background daemons?**
   Every `Order` stores scheduled stage due timestamps in PostgreSQL (`simulator.py`). Whenever `GET /api/orders*`, SSE `/api/orders/{id}/events`, or MCP `track_order` runs, idempotent catch-up advances all overdue stages inside a DB transaction.
8. **How does Vercel Python compatibility work with MCP Streamable HTTP and Neon?**
   `api/index.py` wraps `create_app()`, `MCPASGIEndpoint` falls back to per-request stateless `StreamableHTTPSessionManager.run()` when ASGI lifespan is skipped, DNS rebinding protection is disabled cleanly for hosted domains (`TransportSecuritySettings`), and SQLAlchemy automatically uses `NullPool` when `VERCEL=1` with Neon `-pooler`.
9. **What happens if Gemini returns `429` or is completely unreachable?**
   `GeminiAdapter` fails over from `GEMINI_API_KEY_PRIMARY` (`gemini-3.5-flash-lite`) to `GEMINI_API_KEY_FALLBACK` (`gemini-3.1-flash-lite`). If both fail, `orchestrator.py` uses safe deterministic extraction where valid or returns an honest `LLM_UNAVAILABLE` message while search, cart, orders, and `/mcp` remain `100%` live.
10. **How did you ensure Gemini API keys can never appear in logs?**
    Keys are passed in the `x-goog-api-key` header instead of URL query strings, `httpx` logger is clamped to `WARNING`, and `redact_sensitive()` masks `AIza...`, `AQ....`, and `Bearer ...` patterns in structured error logs.
11. **How is group ordering isolated across host and guest participants?**
    Guests receive a hashed invite session (`X-Group-Token` / `HttpOnly` cookie), every participant's item addition validates against BOTH the restaurant/open lock and that participant's restrictions (`422` on violation without weakening the host's profile), any item mutation invalidates stale group confirmations (`CONFIRMATION_STALE`), and only the group host can close or place the order.
12. **How are dish images mapped and verified without fake placeholders?**
    `46` unique culinary concepts in `images/manifest.json` (`reviewed: true`, Wikimedia/free license provenance) generate processed WebPs in `frontend/public/images/web/` mapped to all `3,000` dishes; `scripts/check_images.py` enforces strict `46/46` presence, uniqueness, non-zero size, and `3,000/3,000` coverage.
13. **How do Hinglish & Tamil-English respect the exact same safety rules?**
    Deterministic alias tables (`food_ontology.yaml`) and `restriction_guard.py` normalize quantities (`do`/`rendu`), negations (`nahi`/`vendam`), allergens (`moongphali`/`verkadalai`), and budget (`ke andar`/`kulla`) into the same `QueryIntent` and SQL/policy engine used for English.
14. **How are evaluator requests protected from login/chat rate limits?**
    `/api/eval/token` mints a dedicated `eval_token` (`is_eval=true`) isolated per request, `/api/eval/token` has its own dedicated high burst limit, and all commerce endpoints use separate scoped Postgres rate limits (`rate_limits` table).
15. **What deliberately wasn't claimed as shipped?**
    Optional **ChatGPT OAuth 2.1 + PKCE (`M8`/`REQ-X7`)** stays honestly marked `not present` because an eligible ChatGPT Business/Enterprise/Edu workspace admin approval was outside scope; standard bearer `/mcp` works directly for evaluators and MCP clients.
