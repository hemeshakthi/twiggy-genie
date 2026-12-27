# Feature Traceability Matrix

Retains all test IDs from `docs/reference/loose/TRACEABILITY.md`, `BUILD_PLAN_v3.md`, and `UI_EDGE_CASE_REGISTER.md`, and adds `IM*` (food images) and `EX*` (extras).  
**Acceptance Rule:** Every test must assert **expected response + persisted PostgreSQL state + safety outcome** (never text alone).

| Test ID | Req ID | Case | Component | Screens | API / Tool | Target Phase |
|---|---|---|---|---|---|---|
| `D1–D5` | `REQ-M5` | `veg` blocks `nonveg` & `egg`; `eggetarian` allows `veg+egg`; `jain` requires `jain_friendly=true`; `nonveg` allows all | `policy.py` | `S05`, `S07`, `S08` | `A4`, `A8`, `A9`, `/mcp` | Phase 3–4 |
| `D6–D8` | `REQ-M5` | Single/multi allergen block; profile change after cart add revalidates & blocks preview | `policy.py` | `S05`, `S08`, `S09` | `A8`, `A9`, `A11` | Phase 5 |
| `D9–D11` | `REQ-M5` | Chat exclusion stored; profile restriction cannot be loosened; cross-contact warning at preview | `restriction_guard.py`, `policy.py` | `S07`, `S09` | `A11`, `A16` | Phase 5, 7 |
| `D12` | `REQ-BG` | Group per-person restrictions checked against each member | `group_service.py` | `S15` | `A20` | Phase 11 |
| `D13` | `REQ-M4` | Unsupported ingredient ("no onion") -> honest "cannot verify" | `intent_parser.py` | `S07` | `A16` | Phase 7 |
| `RS1`, `GD1–GD8` | `REQ-M5` | Profile allergy kept (`RS1`); `"No peanuts"` (`GD1`), retraction repeat-back (`GD2`), `"don't mind"` (`GD3`), `"without peanut sauce"` (`GD4`), `"not without"` (`GD5`), friend (`GD6`), `"used to avoid"` (`GD7`), quoted menu text (`GD8`) | `restriction_guard.py` | `S07` | `A16` | Phase 4, 7 |
| `S1–S5` | `REQ-M5` | Address/pre-approval/competitor injection in 8 restaurants never exposed; guest-name XSS/injection (`S4`); wrong restaurant `"Spice House 7"` (`S5`) | Serializers, `UI`, `clarification.py` | `S05`, `S07`, `S15` | `A4`, `A7`, `A8`, `A16`, `A20`, `/mcp` | Phase 3–7, 11 |
| `B1–B9` | `REQ-M5` | Stated limit hard; profile budget ack; `> ₹2,000` (`2000` ok, `2001` ack); scope ambiguity; qty crosses limit (`STALE`); no invented fees; bad qty (`-1, 1.5, 10000`); `#5` Pune paneer biryani impossible | `pricing.py`, `policy.py`, `search_service.py` | `S04`, `S07`–`S09` | `A4`, `A9`, `A11`, `A16` | Phase 4–5, 7 |
| `T1–T7` | `REQ-M2c` | Closed flag (`D0301`); closes after preview; overnight `18:00-02:00` IST; dish unavailable; price change (`STALE`); ETA ceiling (`<=30`); city-centre disclosure | `policy.py`, `eta.py`, `order_service.py` | `S04`, `S05`, `S09`, `S10` | `A4`, `A8`, `A11`, `A12` | Phase 3–5 |
| `F1–F4` | `REQ-M1/2a/ENG` | Exact/best match rank first (`chikn biriyani`); city case-insensitive (`bengaluru`); token rate limit `429` without blocking normal eval; concurrent duplicate signup (`1 created, 1 409`) | `search_service.py`, `auth_service.py`, `rate_limit.py` | `S01`–`S04` | `A0`, `A1`, `A4` | Phase 3–4 |
| `Q1–Q10` | `REQ-M2a/4/BH` | Typos, regional (`kozhi`, `murgh`), Hinglish negation (`moongfali nahi, 300 se kam`), Tamil-English (`peanut vendaam, kaaram venum`), semantic (`like butter chicken but veg`), vague (`something nice`), no match (`chinese` + soy), contradiction (`veg chicken biryani`), double negative (`not non-veg`), unknown (`sushi`) | `search_service.py`, `restriction_guard.py`, `clarification.py` | `S04`, `S07` | `A4`, `A16` | Phase 4, 7, 10 |
| `C1–C8` | `REQ-M4` | No referent (`make it two`), qty edit revokes preview, constraint accumulation/correction, multi-action (`add idli + cancel last order`), ordinal (`second one`), stale `yes`, `yes but make it two` (edit, not approve), `don't order yet` | `context_resolver.py`, `orchestrator.py` | `S07`, `S09` | `A12`, `A16`, `A17` | Phase 7 |
| `K1–K3` | `REQ-M2b` | `CART_CONFLICT`, concurrent adds (`version +2`), parallel add during `place_order` | `cart_service.py`, `order_service.py` | `S08`, `S09` | `A9`–`A12` | Phase 5 |
| `X1–X9` | `REQ-M3` | Invalid/expired/reused/cross-user/20-parallel/lost-response/rollback/superseded confirmations; LLM timeout after `place_order` reports DB order | `confirmation_service.py`, `order_service.py`, `orchestrator.py` | `S07`, `S09`, `S10` | `A11`, `A12`, `A16`, `/mcp` | Phase 5–7 |
| `O1–O4`, `SIM1`, `AP1` | `REQ-M2c` | Cancel race vs simulator `PREPARING`; illegal state skip; cross-user track/cancel; `require_app_approval` (`APPROVAL_REQUIRED` then approved); restart catch-up writes each status once | `simulator.py`, `order_service.py` | `S09`–`S11` | `A12`, `A12b`, `A13`, `A15` | Phase 5, 12 |
| `M1–M8` | `REQ-M3` | Missing/bad/revoked/expired bearer `401`; no `user_id` override; bad `Origin` `403`; malformed/out-of-order tool call; rate limit `429`; Inspector + real client; optional PKCE OAuth (`M8` only if Phase 12 enabled) | `mcp/auth.py`, `mcp/tools.py`, `mcp/server.py` | `S14` | `/mcp`, `A0`, `A19` | Phase 6, 12 |
| `G1–G6`, `GP1–GP4` | `REQ-BG` | Invite guessing/expiry; owner leaves -> group expires; removed member denied & lines cleared; concurrent adds; guest cannot order/edit others; late edit -> `STALE`; guest cannot lift host allergy | `group_service.py` | `S15` | `A20` | Phase 11 |
| `V1–V4` | `REQ-BV` | Misheard transcript editable before send; barge-in stops TTS; unclear `"yeah... no"` asks again; no mic / denied fallback to text | `voice/` | `S07`, `S19` | `A16` | Phase 10 |
| `R1–R6`, `U1–U3`, `P1–P4` | `REQ-ENG/G3/BW` | LLM 429/timeout/bad JSON fallback; LLM completely off browse/cart/order; SSE reconnect; simulator restart; two tabs; double click; 360px mobile; a11y; offline/loading/error/empty; Alembic upgrade; Neon backup/restore; rollback; weather down fallback | `llm_adapter.py`, `simulator.py`, `frontend/`, `context_service.py` | All | All | Phase 3–14 |
| `EV1–EV5`, `E1–E11` | `REQ-M6/G1/G2` | Reproducible eval script; clean clone; honest UI trace = server log; `usual` (`>=3` orders); IST meal-time change; bad CSV/JSON import fails loudly (`E1`); unsupported city; address change `STALE`; multi-address; closing soon warning; delete memory; 1-off order not `usual`; expired session preserves cart; allergy beats memory; multi-person message; clock-time deadline in IST | `scripts/`, `memory_service.py`, `context_service.py` | `S02`–`S13` | `A1`–`A21` | Phase 3–13 |
| `IM1–IM4` | `REQ-IMG` | 46/46 assets >=600x450 valid WebP; 3,000/3,000 dish IDs mapped once; manual review + provenance recorded; missing image placeholder without CLS | `scripts/check_images.py`, `DishImage` | `S03`–`S11`, `S17` | `A4`, `A7`–`A13` | Phase 9 |
| `UE1–UE24` | `REQ-ENG` | All 24 UI recovery cases from `UI_EDGE_CASE_REGISTER.md` (empty search, closed restaurant, timer expiry, offline, stream drop, mobile keyboard, slow DB, order-saved timeout check) | `frontend/` | `S01`–`S21` | `A1`–`A24` | Phase 8, 13 |
| `EX1–EX9` | `REQ-X1..X9` | Favourites/recent searches (`EX1`), saved meals revalidated (`EX2`), restaurant comparison (`EX3`), group budget split (`EX4`), notices from events (`EX5`), app approval (`AP1`), optional OAuth (`M8`), Tamil-English (`Q4`), optional PWA offline guard (`EX9`) | `services/`, `frontend/` | `S03`, `S12`, `S15`–`S20` | `A20`–`A24` | Phase 11–12 |

---

## Phase 3 Verified Evidence (Local + Hosted Neon PostgreSQL)

| Test IDs Verified | Test Function / Command | Outcome |
|---|---|---|
| `P1`, `E1`, `seed 120/3000/46` | `alembic upgrade head`, `python scripts/seed_database.py` (×2), `test_dataset_seeded_counts_and_bad_copy_fails_loudly` | **Passed** (`120`/`3,000`/`46` idempotent; corrupt copy raises `DatasetValidationError`) |
| `D1–D7`, `T1`, `T3` | `test_policy_matrix_and_overnight_hours`, `test_sql_to_python_policy_parity_all_diets` | **Passed** (pure policy + SQL parity across `veg`, `jain`, `eggetarian`, `nonveg`, overnight `18:00-02:00`) |
| `F1`, `F2`, `B1`, `T6`, `T7`, `E2`, `S1`, `M1` | `test_eval_token_profile_search_f1_f2_s1_t6_b1` | **Passed** (no `description` across all 8 injection restaurants, `chikn biriyani` ranking, `max_eta`, `Mumbai` empty dessert) |
| `F4`, `M2`, `X4`, `E4` | `test_signup_concurrency_f4_cookies_csrf_addresses_tokens_and_isolation` | **Passed** (concurrent duplicate signup -> `201` + `409`, CSRF check, token revoke, cross-user address `404`) |
| `F3` | `test_rate_limit_f3_triggers_429_without_blocking_normal_runs` | **Passed** (burst returns `429 RATE_LIMITED`) |
| `health` | `test_health_ready_endpoint`, `test_sync_sqlalchemy_select_1`, `test_async_sqlalchemy_select_1`, `test_alembic_unpooled_connection` | **Passed** (`/health/live`, `/health/ready` + Neon `SELECT 1`) |

---

## Phase 4 Verified Evidence (Ontology, Guard A, Retrieval, Benchmark A–E, EXPLAIN)

| Test IDs Verified | Test Function / Script | Outcome |
|---|---|---|
| `Ontology 46/46` | `test_ontology_46_concepts_zero_alias_collisions`, `seed_database.py` | **Passed** (`46/46` concepts, `0` alias collisions, `provenance` validated) |
| `RS1`, `GD1–GD8`, `D13`, `B5`, `Q8`, `Q9`, `E11` | `test_guard_gd_rs1_b5_q8_q9_d13_e11_and_context_merge` | **Passed** (`restriction_guard.py` + `context_resolver.py` monotonic safety, traps, IST clock deadlines, Hinglish/Tamil-English, eggless/free-of) |
| `QueryIntent closed list + repair` | `test_query_intent_closed_vocabulary_and_bounded_repair` | **Passed** (rejects invented `concept_ids`, 1 bounded repair call, safe semantic fallback when LLM unavailable) |
| `Q1–Q10`, `B1`, `F1`, `S1`, `N+1` | `test_search_retrieval_diversity_no_results_and_no_n_plus_1` | **Passed** (`/api/search` exact/typo/alias, diversity `<=2/rest`, zero injection markers, `<=10` SQL statements, all no-result fixtures `sushi`, `hot tomato soup`, Pune `paneer biryani`, eggless brownie, soy/egg/shellfish impossibilities) |
| `SQL EXPLAIN` | `test_postgres_explain_plans_use_indexes` | **Passed** (verified `Bitmap Index Scan` / `Index Scan` across `restaurants`, `dishes`, `food_ontology`) |
| `Benchmark A–E (120 queries)` | `scripts/benchmark_search.py --report reports/search_benchmark.json` | **Passed** (`0` policy violations; Run D **92.9%** dev / **89.3%** holdout `Recall@5`; Run E rejected `+0.0pp`) |

---

## Phase 5 Verified Evidence (Cart, Preview, Confirmation, Orders & Catch-Up Simulator)

| Test IDs Verified | Test Function / Command | Outcome |
|---|---|---|
| `0002_phase5_commerce` | `alembic upgrade head` on Neon PostgreSQL | **Passed** (`carts`, `cart_items`, `confirmations`, `orders`, `order_items`, `order_events`, `order_number_seq`, partial unique idempotency index) |
| `K1`, `B7`, `B8`, `D6`, `T1`, `T4` | `test_cart_crud_validation_conflicts_and_policy_revalidation` | **Passed** (bad quantities `-1`/`1.5`/`10000`/`add 0`, closed restaurant `D0301`, diet/allergen block, `409 CART_CONFLICT` + `replace=true`, `set 0` clear, post-add profile allergen revalidation) |
| `K2`, `K3`, `X5`, `X6` | `test_concurrency_cart_adds_and_20_parallel_place_orders` | **Passed** (`5` concurrent cart increments = `5`; `20` parallel `place_order` calls -> `1` `201` order + `19` `409 CONFIRMATION_USED` with `order_id`; idempotency key `200` replay) |
| `X1–X4`, `X8`, `E3`, `T2`, `T5`, `B1–B3` | `test_confirmation_traps_stale_price_closed_ack_and_address_change` | **Passed** (unknown/cross-user `404`, address-change revoke `preview_revoked: true`, expired `409`, `max_total` hard cap `422 BUDGET_EXCEEDED`, `> ₹2,000` `422 ACK_REQUIRED`, DB price change `409 CONFIRMATION_STALE`, post-preview close `422 RESTAURANT_CLOSED`) |
| `SIM1`, `O1`, `O3`, `AP1` | `test_simulator_catchup_cancel_race_isolation_and_app_approval` | **Passed** (restart/idle catch-up with `0` duplicate events across parallel reads, `O1` late cancel -> `409 ORDER_NOT_CANCELLABLE` once `PREPARING`, cross-user `404`, `CANCELLED` stays terminal, `require_app_approval` pauses progression until `POST /api/orders/{id}/approve`) |

---

## Phase 6 Verified Evidence (Streamable HTTP `/mcp` Server & Security Suite)

| Test IDs Verified | Test Function / Script | Outcome |
|---|---|---|
| `M1–M3`, `M5` | `test_mcp_auth_origin_rate_limit_and_personal_token_lifecycle` | **Passed** (`401 AUTH_REQUIRED` missing/invalid, `403 ORIGIN_DENIED` untrusted origin, Inspector origin allowed, `POST /api/tokens` copy-once secret + `DELETE /api/tokens/{id}` -> `401 TOKEN_REVOKED`, expired -> `401 TOKEN_EXPIRED`, `429 RATE_LIMITED` burst) |
| `M1–M4`, `S1`, `K1`, `X4`, `O1`, `O3` | `test_mcp_full_client_session_flow_policy_isolation_and_injection_defense` | **Passed** via official MCP SDK `ClientSession` (`8/8` tools discovered, zero `user_id` args, search/menu/cart-conflict/allergen/qty/preview/place/reuse `order_id`/catch-up track/cancel + cross-user `404` & `0` injection leaks on `R007`) |

---

## Phase 7 Verified Evidence (Genie Orchestrator, Persistence, Guards & SSE Streaming)

| Test IDs Verified | Test Function / Command | Outcome |
|---|---|---|
| `0003_phase7_chat` | `alembic upgrade head` on Neon PostgreSQL | **Passed** (`conversations`, `messages` with partial `(conversation_id, client_message_id, role)` dedupe index, `chat_usage_counters`) |
| `C2`, `C5–C8`, `EV3`, `UE10` | `test_genie_multiturn_edits_approval_replay_and_persistence` | **Passed** (search -> ordinal add -> preview -> `"yes, but make it two"` edit revokes preview without ordering -> `"don't order yet"` -> explicit `"yes"` places order -> `message_id` replay deduplication -> `GET/DELETE /api/chat` persistence/reset keeping orders) |
| `C1`, `C3–C4`, `GD1–GD2`, `RS1`, `S5`, `B3`, `Q6` | `test_genie_guards_retraction_multiaction_high_value_and_wrong_restaurant` | **Passed** (`"make it two"` empty clarify, `"something nice"` clarify, `"Spice House 7"` honest not-found, `"no peanuts"` -> `"actually peanuts are fine"` repeat-back retraction, `>₹2,000` 2-step ack, multi-action add+cancel, profile allergy `RS1` lock) |
| `R2`, `UE9`, quota caps | `test_genie_llm_down_degradation_and_chat_rate_limits` | **Passed** (`422` >4000 chars, simulated total LLM outage emits `LLM_UNAVAILABLE` while Search/Cart/Order continue with `0` LLM calls, hourly `429 RATE_LIMITED`) |

---

## Phase 8 Verified Evidence (React + Vite Frontend `S01–S21`, Accessibility & Responsive E2E)

| Check Scope | Tool / File | Outcome |
|---|---|---|
| TypeScript & Vite Bundle | `cd frontend && npm run build` (`tsc -b && vite build`) | **Passed** (`1731` modules -> `frontend/dist/`) |
| Compare API, Same-Origin CSRF & SPA Fallback | `backend/tests/test_phase8_compare.py` + `test_phase3_foundation.py` | **8 passed** (live Neon PostgreSQL) |
| Full E2E + `@axe-core/playwright` + Responsive (`1280px`, `768px`, `360px`) | `frontend/tests/e2e.mjs` | **Passed** (`S01–S21` navigation, cookie+CSRF signup/setup, Compare `R001/R007`, Search, Dish Detail Modal, 409 Replace Cart, Cart, Preview + Order + Cancel, Reorder, Genie SSE + Tool Trace, Profile Address CRUD, Connect MCP copy-once token + revoke, Suggestions, Notices, `0` critical/serious axe violations, `0px` horizontal overflow across desktop/tablet/360px mobile) |

---

## Phase 10 Verified Evidence (G1–G3, Hinglish & Voice Bonus + Full Regression)

| Test IDs Verified | Test Function / Command | Outcome |
|---|---|---|
| `0004_phase10_memory` | `alembic upgrade head` + `python scripts/seed_database.py` on Neon PostgreSQL | **Passed** (`preference_memories`, `profiles.memory_cleared_at`, `46` concepts, `120` restaurants, `3,000` dishes synced) |
| `Q2–Q4`, `V3` | `test_hinglish_and_voice_hesitation_unit_extraction` | **Passed** (`do masala dosa bina moongfali 300 ke andar kam mirchi`, `ek pao bhaji aur dahi mat dalna`, `yeah... no` / `haan... nahi` hesitation clarify, `30 minutes` ETA non-qty isolation) |
| `G1`, `G2`, `P5`, `E6–E9`, `EV3`, `EV4` | `test_g2_memory_derivation_revalidation_delete_and_genie_hinglish` | **Passed** (0 memories `<3` orders -> `1` usual `=3` real orders -> `E7` dairy allergen update blocks usual with `422 POLICY_BLOCKED` -> Hinglish Genie reply + `trace_id`/`duration_ms` correlation -> cross-user `404` -> delete-one suppression + clear-all) |
| `G3`, `R3`, `R4`, `SIM1`, `UE11` | `test_g3_live_order_sse_catchup_and_isolation` | **Passed** (`GET /api/orders/{id}/events` emits `retry: 2000`, catches up DB due timestamps to `PREPARING`, `simulated: true`, cross-user `404`) |
| Full Backend Regression (Phases 3–10) | `python -m pytest backend/tests/ -v` | **31 passed** in `673.88s` on live Neon PostgreSQL |
| Frontend Build + Full E2E (`V1–V4`, SSE reload, Memory, Hinglish, Axe, `360px`/Tablet/Desktop) | `cd frontend && npm run build` + `node frontend/tests/e2e.mjs` | **Passed** (`0` page errors, `0` critical/serious axe violations, `0px` horizontal overflow, SSE reconnect across `page.reload()`, V1 editable transcript + V2 TTS barge-in + V4 unsupported fallback) |

---

## Phase 11 Verified Evidence (Group Ordering `S15`, Informational Split `EX4` & Time/Weather Context `S18`)

| Test IDs Verified | Test Function / Command | Outcome |
|---|---|---|
| `0005_phase11_group_context` | `alembic upgrade head` on Neon PostgreSQL | **Passed** (`groups`, `group_participants`, `group_items`, `weather_cache`, nullable `confirmations.cart_id` + `confirmations.group_id`, `profiles.suggestions_opt_out`) |
| `D12`, `S4`, `G1–G6`, `GP1–GP4`, `EX4` | `test_group_order_end_to_end_isolation_and_rate_limit` | **Passed** (invite rate limit `429 RATE_LIMITED`, 2-client isolation, per-participant Jain/peanut `422 DIET_BLOCKED`/allergen enforcement without altering host profile, `409 CART_CONFLICT`, `403 OWNER_ONLY`, late-edit `CONFIRMATION_STALE`, `DELETE` member -> `403 PARTICIPANT_REMOVED`, `>₹2,000` ack + real `Order` with `participant_name` attribution + idempotent replay, `close` -> `EXPIRED`/`410 GROUP_CLOSED`, informational split disclaimer) |
| `P4`, `EV5`, `S18` | `test_ist_meal_period_boundaries`, `test_context_suggestions_weather_cache_fallback_and_opt_out` | **Passed** (IST meal periods `08:00`/`13:00`/`17:30`/`22:00`/`02:00`, zero soup concepts, Open-Meteo CC BY 4.0 attribution + `weather_cache` hit reuse, strict diet/allergen/budget/`is_open` filtering, persistent `POST /api/suggestions/opt-out`, honest outage time-only fallback) |
| Phase 11 Backend Tests + Full Suite Regression | `python -m pytest backend/tests/test_phase11_group_and_context.py -v` (`3 passed`) + `python -m pytest backend/tests/ -v` (`31/31` Phases 3–10 & `2/3` Phase 11 prior to test-IP isolation -> `3/3` Phase 11 after) | **Passed** on live Neon PostgreSQL |
| Phase 9 Assets Guard | `python scripts/check_images.py` | **COMPLETE** (`concepts=46 \| mapped_dish_ids=3000 \| missing=0 \| invalid=0 \| unreviewed=0 \| duplicate_files=0`) |
| Frontend Build + 2-Context Group & Suggestions E2E (`S15`, `S18`, `UE17–UE19`) | `cd frontend && npm run build` (`tsc -b && vite build`) + `node frontend/tests/e2e.mjs` | **Passed** (`0` page errors, `0` critical/serious axe violations across desktop, `768px` tablet & `360px` mobile, host `/groups` create + mobile guest `/g/:invite` join/add + host refresh/preview/place -> `/orders/:id` `"For Aarav"`, `/suggestions` IST meal window & opt-out toggle) |

---

## Phase 12 Verified Evidence (Agreed Extras `EX1–EX9`, `Q4` Tamil-English; Optional OAuth Honestly Excluded)

| Test IDs Verified | Test Function / Command | Outcome |
|---|---|---|
| `0006_phase12_extras` | `alembic upgrade head` on Neon PostgreSQL | **Passed** (`user_favourites`, `recent_searches`, `saved_meals`, `dismissed_notices`) |
| `Q4` Tamil-English (`REQ-X8`) | `test_tamil_english_q4_unit_guard`, `test_extras_favourites_recent_saved_meals_notices_and_tamil_genie` | **Passed** (`rendu masala dosa verkadalai vendam 400 kulla`, `onnu elumichai sadam muttai illama nalla kaaram`, `detect_tamil_english`, live Genie SSE `tamil_english` reply & persisted metadata) |
| `EX1`, `EX2`, `EX5` (`REQ-X1/X2/X5`) | `test_extras_favourites_recent_saved_meals_notices_and_tamil_genie` | **Passed** (`GET /api/search` auto-recording + cross-user `404` delete + clear, dish/restaurant favourites + unknown `404`, cart-saved meal combo + duplicate `409` + conflict `409`/`replace=true` + post-save allergy tightening `422`, persisted `OrderEvent` activity notice + dismiss persistence) |
| Phase 12 + Regression Re-checks | `python -m pytest backend/tests/test_phase12_extras.py -v` (`2 passed` in `97.53s`) + `test_phase4_search_and_guard.py` + `test_phase10_features.py` (`8 passed` in `163.87s`, search `sql_count <= 10` preserved) | **Passed** on live Neon PostgreSQL |
| Frontend Build + Full E2E (`S01–S21`, `EX1–EX9`, `UX`, WCAG 2.2 AA `target-size`) | `cd frontend && npm run build` + `node frontend/tests/e2e.mjs` | **Passed** (`0` page errors, `0` critical/serious axe violations including WCAG 2.2 `target-size` on recent-search chips, `0px` overflow across desktop/`768px` tablet/`360px` mobile `/saved`, `/notices`, `/groups`, `/suggestions`) |
| `M8` / `REQ-X7` ChatGPT OAuth 2.1 | — | **Not implemented** (no eligible Business/Enterprise/Edu workspace approval; standard bearer `/mcp` preserved intact) |

---

## Phase 13 Verified Evidence (Evaluation Harness, Security & Hidden-Test Rehearsal)

| Check / Suite | Script / Test | Outcome |
|---|---|---|
| Official 40 Intents + Unseen 18 + 15-Task `/mcp` Rehearsal | `python scripts/run_evals.py --report reports/eval_report.json` | **Passed** (`40/40` official `100.0%`, `18/18` unseen `100.0%`, `15/15` `/mcp` rehearsal `H01–H15`, `0` policy/injection violations, `p50=4218.5ms`, `p95=8531.0ms`) |
| All 8 Injected Restaurants, Log Redaction, Auth/CSRF/Origin, Soak | `backend/tests/test_phase13_security_and_rehearsal.py` + `test_phase4/7/10/12` | **15 passed** in `469.09s` on Neon (`0` leaks across `R007..R118`, `x-goog-api-key` header hardening, `10`-parallel double-order soak = `1` order + `9` `409`) |
| Dependency & Asset Integrity Audit | `npm audit --omit=dev --audit-level=high` + `python scripts/check_images.py` + `requirements.txt` AST audit | **Passed** (`0` npm prod vulnerabilities, `46/46` images `COMPLETE`, all runtime imports present) |
| Hardening & Failure Walkthrough Report | [`docs/PHASE13_EVAL_AND_HARDENING.md`](PHASE13_EVAL_AND_HARDENING.md) | Documented trace, root cause, code diff & before/after verification (`be85fae` rollback anchor) |

---

## Phase 14–15 Verified Evidence (Deployment Packaging, Local Production ASGI Smoke & Competition Handoff)

| Item | File / Script | Status |
|---|---|---|
| Production ASGI Entrypoint, Vercel & Render Blueprints | `api/index.py`, `requirements.txt`, `vercel.json`, `render.yaml`, `backend/app/core/config.py` | **Live deployed & verified on Vercel** (`https://twiggy-genie-blush-chi.vercel.app`, ASGI path-restoration middleware + static SPA exclusions; Render `render.yaml` preserved as fallback) |
| Live Smoke Verifier & Safe Demo Reset | `scripts/smoke_live.py`, `scripts/demo_reset.py`, `reports/smoke_live.json` | **6/6 checks passed live on Vercel (`ed3b531`)** (`health_live_and_ready`, `spa_and_image_asset`, `eval_token_search_and_injection_guard`, `web_commerce_suggestions_and_groups`, `genie_chat_sse`, `mcp_all_8_tools_streamable_http` in `185.63s` + live edge-case/M4 swap sweep) + live headless Chromium UI check (`0` console errors, WebP images & guardrails verified) |
| Post-Fix M4 `swap` & Fresh M6 Evals (`ed3b531`) | `backend/tests/test_phase7_genie_chat.py`, `scripts/run_evals.py`, `scripts/benchmark_search.py`, `node frontend/tests/e2e.mjs` | **9/9** Phase 4/7 tests (`271.01s`), **40/40** official + **18/18** unseen + **15/15** `/mcp` rehearsal (`0` violations, `0.72` avg tool calls, `7` LLM calls / `9,956` tokens / `$0.00` free tier, `p50=3523ms`, `p95=7828ms`), search Run D `92.9%`/`89.3%` `Recall@5`, Playwright E2E + Axe `0` violations |
| Deployment Operations & 20-Min Walkthrough Kit | [`docs/DEPLOYMENT.md`](DEPLOYMENT.md), [`docs/WALKTHROUGH.md`](WALKTHROUGH.md), [`docs/FINAL_COMPETITION_READINESS_REPORT.md`](FINAL_COMPETITION_READINESS_REPORT.md), [`README.md`](../README.md) | **Ready** (3-line blurb, timed 20-min outline, 15 evaluator Q&As, full QA & competition scoring report, 31 Jan 2027 continuity checklist) |
