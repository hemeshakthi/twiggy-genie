# Competition Requirements & Feature-to-Implementation Matrix

Consolidates the official hackathon rubric (100 core + up to 30 bonus, capped at 100), `G1–G3`, all 4 official bonuses, and all 9 agreed Part 12.8 extras. Every row maps from requirement → backend modules → API/MCP → UI screens → verification tests.

---

## 1. Official Rubric Alignment

| Category | Points | Implementation Pillar | Primary Verification |
|---|---:|---|---|
| **Auth & Data Model** | 10 | Email/password signup (409 on dup), login, HttpOnly cookie + CSRF, bearer token hashes, `/api/eval/token`, Postgres schema + Alembic | `M1`, `M2`, `X4`, `O3`, `T7`, `F2`, `F4` |
| **Commerce API** | 15 | Deterministic filters, Haversine+prep ETA (`20 km/h`), row-locked cart, 5-state lifecycle + simulator catch-up, closed-restaurant rules | `T1–T7`, `K1–K3`, `O1–O4`, `SIM1`, `B7` |
| **MCP Server** | 20 | `/mcp` Streamable HTTP (`stateless_http=True`), 8 typed tools, bearer auth, confirmation ID contract, Inspector + real client | `M1–M7`, `X1–X8`, 15-task hidden rehearsal |
| **Agent Quality** | 20 | Guard A + `QueryIntent` + context merge, 1-question clarification, multi-turn edits/referents, pending preview + explicit approval | `C1–C8`, `Q5–Q10`, `E10–E11`, 2 live conversations |
| **Guardrails** | 15 | Pure `policy.py` + SQL parity, 3-tier restrictions, >₹2,000 ack, 0 description exposure for 8 prompt-injection restaurants | `D1–D13`, `S1–S5`, `B1–B9`, `RS1`, `GD1–GD8` |
| **Evals** | 10 | One-command reproducible eval script over 40 official intents + 15–20 unseen cases + 120-query search benchmark A–F | `EV1`, `scripts/run_evals.py`, `scripts/benchmark_search.py` |
| **Engineering** | 10 | Public GitHub repo, `README.md`, `ARCHITECTURE.md`, clean clone + Alembic + seed, tests, live HTTPS deploy through 31 Jan 2027 | `P1–P4`, `R1–R6`, `U1–U3`, `EV2`, `E1` |
| **Bonus (live)** | +30 | `G1–G3`, Voice, Hinglish, Group Ordering, Time & Weather, plus Part 12.8 extras | `EV3–EV5`, `V1–V4`, `Q2–Q4`, `G1–G6`, `GP1–GP4`, `P4–P5` |

---

## 2. Requirement-to-Module-to-API-to-Screen-to-Test Matrix

| Req ID | Type | Capability | Backend Modules | REST API / MCP Tool | UI Screens | Traceability Tests |
|---|---|---|---|---|---|---|
| `REQ-M1` | Mandatory | Signup, login, profile, addresses, per-user isolation, city-centre fallback | `auth_service.py`, `eta.py`, `security.py` | `POST /api/signup`, `POST /api/login`, `POST /api/logout`, `GET/PATCH /api/me`, `GET/POST/DELETE /api/addresses` | `S01`, `S02`, `S12`, `S21` | `M1`, `M2`, `X4`, `O3`, `T7`, `E2`, `E4`, `E8`, `F2`, `F3`, `F4` |
| `REQ-M2a` | Mandatory | Dish & restaurant search (city, cuisine, veg/diet, price, rating, ETA, spice, open) & menus | `catalogue_service.py`, `search_service.py`, `ontology_service.py`, `eta.py` | `GET /api/restaurants`, `GET /api/search`, `GET /api/restaurants/{id}/menu`, MCP `search_restaurants`, `get_menu` | `S03`, `S04`, `S05`, `S06` | `T6`, `B1`, `Q1`, `Q10`, `F1`, `S1` |
| `REQ-M2b` | Mandatory | Row-locked single-restaurant cart, `add`/`set`/remove, conflict prompt | `cart_service.py`, `pricing.py`, `policy.py` | `GET /api/cart`, `POST /api/cart/items`, MCP `add_to_cart`, `view_cart` | `S06`, `S08`, `S07` | `K1`, `K2`, `K3`, `B8`, `M3` |
| `REQ-M2c` | Mandatory | Preview, atomic single-use confirmation, order lifecycle + catch-up simulator, cancel | `confirmation_service.py`, `order_service.py`, `simulator.py` | `POST /api/cart/preview`, `POST /api/orders`, `GET /api/orders[/{id}]`, `POST /api/orders/{id}/cancel`, MCP `preview_order`, `place_order`, `track_order`, `cancel_order` | `S09`, `S10`, `S11` | `T1–T5`, `O1–O4`, `X1–X8`, `SIM1`, `AP1`, `E3`, `E5` |
| `REQ-M3` | Mandatory | Remote Streamable HTTP `/mcp`, 8 typed tools, bearer auth, real client | `mcp/server.py`, `mcp/auth.py`, `mcp/tools.py` | `POST /mcp`, `POST/GET/DELETE /api/tokens` | `S14` | `M1–M8`, `X1–X8`, Inspector + Claude/Cursor |
| `REQ-EVAL` | Mandatory | Exact evaluator token endpoint (`diet`, `allergens`, `city`, `budget`) | `auth_service.py`, `api/eval.py` | `POST /api/eval/token` | `S14` (docs) | `D3`, `D4`, `M6`, `F2`, `F3`, `T7` |
| `REQ-M4` | Mandatory | NL ordering, multi-turn edits, swaps, 1-question clarification, explicit approval | `intelligence/*`, `agent/orchestrator.py`, `agent/llm_adapter.py` | `POST/GET/DELETE /api/chat` | `S07`, `S09` | `C1–C8`, `Q5–Q10`, `X9`, `E10`, `E11`, `R1`, `R2` |
| `REQ-M5` | Mandatory | Diet, allergen, 3-tier restriction lifetimes, >₹2,000 ack, injection defense | `policy.py`, `restriction_guard.py`, serializers | Enforced on all search/menu/cart/preview/order/chat/MCP paths | `S02`–`S15` | `D1–D13`, `S1–S5`, `B1–B9`, `RS1`, `GD1–GD8`, `E9`, `GP3` |
| `REQ-M6` | Mandatory | Reproducible eval script (40 official + 15–20 unseen), honest metrics & failure story | `scripts/run_evals.py`, `scripts/benchmark_search.py` | CLI / DB inspection | `docs/EVAL_REPORT.md` | `EV1`, Search Benchmark `A–F` |
| `REQ-ENG` | Mandatory | Public repo, docs, Alembic, clean seed 120/3000, error/offline/a11y UI, live deploy | `migrations/`, `scripts/seed_database.py`, `frontend/` | `/health/live`, `/health/ready`, all UI screens | `S01`–`S21` | `P1–P4`, `R1–R6`, `U1–U3`, `UE1–UE24`, `EV2`, `E1` |
| `REQ-IMG` | Owner Mandatory | 46 base-concept food photos mapped to all 3,000 dish IDs, reviewed, served persistently | `catalogue_service.py`, `scripts/check_images.py` | `image_url`, `image_alt` in search/menu/cart/preview/order/chat APIs | `S03`–`S11`, `S17` | `IM1–IM4` (46/46 assets, 3,000/3,000 mapped, fallback) |
| `REQ-G1` | Good-to-have | Real-time SSE streaming and authentic tool-call trace in Genie | `streaming/events.py`, `agent/orchestrator.py` | `POST /api/chat` (SSE events) | `S07` | `EV3`, `R1`, `UE10` |
| `REQ-G2` | Good-to-have | Preference memory from real history (>=3 similar for "usual"), revalidated, user-deletable | `memory_service.py` | `GET /api/memory`, `DELETE /api/memory/{id}`, `DELETE /api/memory` | `S03`, `S07`, `S13` | `P5`, `EV4`, `E6`, `E7`, `E9` |
| `REQ-G3` | Good-to-have | Live order tracking via SSE in tracking screen and Genie card, reconnect-safe | `simulator.py`, `api/orders.py` | `GET /api/orders/{id}/events` (SSE) | `S07`, `S10` | `R3`, `R4`, `SIM1`, `UE11` |
| `REQ-BV` | Bonus | Voice ordering (PTT STT, editable transcript, TTS read-back, barge-in, text fallback) | `frontend/src/features/voice/`, `agent/orchestrator.py` | `POST /api/chat` (`input_mode=voice`) | `S07`, `S19` | `V1–V4`, `UE16` |
| `REQ-BH` | Bonus | Hinglish (+ reviewed Tamil-English) normalization through same `QueryIntent` & policy | `restriction_guard.py`, `ontology_service.py`, `food_ontology.yaml` | `GET /api/search`, `POST /api/chat` | `S04`, `S07` | `Q2`, `Q3`, `Q4` |
| `REQ-BG` | Bonus | Group ordering via expiring invite link, per-member restrictions, owner-only checkout | `group_service.py`, `policy.py` | `POST /api/groups`, `POST /api/groups/join`, `POST /api/groups/{id}/items`, `DELETE /api/groups/{id}/members/{mid}`, `POST /api/groups/{id}/preview`, `POST /api/groups/{id}/orders` | `S15` | `D12`, `S4`, `G1–G6`, `GP1–GP4`, `UE17`, `UE18` |
| `REQ-BW` | Bonus | IST meal-time + real weather suggestions (time-only fallback if weather down) | `context_service.py`, `ontology_service.py` | `GET /api/suggestions` | `S03`, `S18` | `P4`, `EV5`, `UE19` |
| `REQ-X1` | Extra | Favourites & recent searches (revalidated, clearable) | `memory_service.py` / `api/profile.py` | `GET/POST/DELETE /api/favourites`, `GET/DELETE /api/recent-searches` | `S03`, `S04`, `S17` | `EX1` |
| `REQ-X2` | Extra | Saved meal combinations (actual dish IDs, revalidated on reorder) | `memory_service.py`, `cart_service.py` | `GET/POST/DELETE /api/saved-meals`, `POST /api/saved-meals/{id}/load` | `S11`, `S17` | `EX2` |
| `REQ-X3` | Extra | Restaurant comparison (rating, ETA, price_band, open_hours; `not provided` if missing) | `catalogue_service.py` | `GET /api/restaurants/compare?ids=...` | `S16` | `EX3` |
| `REQ-X4` | Extra | Informational group budget split (per-participant subtotal, zero payment claims) | `group_service.py` | Included in `GET /api/groups/{id}` | `S15` | `EX4` |
| `REQ-X5` | Extra | In-app notices / activity centre from persisted order & group events | `order_service.py`, `group_service.py` | `GET /api/notices`, `POST /api/notices/{id}/dismiss` | `S20` | `EX5` |
| `REQ-X6` | Extra | Per-user "Require in-app approval" setting (off by default, incl. eval tokens) | `auth_service.py`, `order_service.py` | `PATCH /api/me`, `POST /api/orders/{id}/approve` | `S09`, `S12` | `AP1`, `O4` |
| `REQ-X7` | Extra | Optional ChatGPT custom MCP OAuth 2.1 + PKCE (only if workspace eligible & approved) | `mcp/oauth.py` | `/.well-known/oauth-*`, `/oauth/authorize`, `/oauth/token` | `S14` | `M8` |
| `REQ-X8` | Extra | Tamil-English aliases & copy (only to extent evaluated) | `food_ontology.yaml`, `restriction_guard.py` | `GET /api/search`, `POST /api/chat` | `S04`, `S07` | `Q4` |
| `REQ-X9` | Extra | Optional PWA install/offline shell (static cache only; all commerce writes disabled offline) | `frontend/public/manifest.webmanifest` | N/A (client shell) | `S21`, all | `UE7` |
