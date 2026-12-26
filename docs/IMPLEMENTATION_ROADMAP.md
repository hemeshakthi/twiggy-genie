# Implementation Roadmap & Unresolved Owner Decisions

Reconciles Master Execution Guide (Phases 3–15), Build Plan V3 milestones, and the Vercel + Neon + Gemini deployment decision update.

---

## 1. Sequenced Build Phases (No Skipping Exit Gates)

| Master Phase | Build Plan V3 Alignment | Scope | Exit Gate |
|---|---|---|---|
| **Phase 3** | Step 1a, 1b + **Vercel/Neon Deployment Spike** | Alembic schema from empty DB, idempotent dataset seed (`120`/`3,000`), `policy.py`, auth/sessions/CSRF, `POST /api/eval/token`, profile & addresses, `F1–F4`, health checks, **plus Vercel Python + Neon + stateless `/mcp` spike** | Migrations + idempotent seed verified on Neon; `F1–F4` + ownership tests pass; Vercel deployment spike verifies routing, Neon pooling & stateless MCP viability (or confirms Render backend fallback). |
| **Phase 4** | Step 1a/1b Search & Benchmark | Versioned 46-concept `food_ontology.yaml` (`dataset|curator`), Guard A, `QueryIntent`, exact/alias/FTS/`pg_trgm` + RRF (`k=60`) + SQL hard filters + fallback, **120-query benchmark A–E** | Zero policy violations; all `Q*` & no-result fixtures pass; benchmark report committed. |
| **Phase 5** | Step 2 Commerce & Simulator | Row-locked cart (`SELECT ... FOR UPDATE`), `CART_CONFLICT`, preview + snapshot hash, atomic single-use confirmation (`>₹2,000` ack), `place_order`, `cancel_order`, persisted due-time simulator + catch-up (`SIM1`) | Full `K*`, `X*`, `O*`, `T*`, `B*`, `SIM1` Postgres concurrency & restart tests pass. |
| **Phase 6** | Step 2–3 MCP Server & Attack Suite | Official MCP Python SDK Streamable HTTP at `/mcp` (`stateless_http=True`), 8 typed tools, bearer hash auth, `Origin` check, `S/X/K/M` attack suite, **MCP Inspector + real client live order** | All 8 tools work in Inspector + 1 real assistant on public HTTPS URL; 0 violations. |
| **Phase 7** | Step 4 Genie Agent & State | `orchestrator.py` (Guard A → `QueryIntent` via `GeminiAdapter` → merge → clarify/act → tools → grounded reply), `place_order` withheld from LLM tools, persistent conversation + `last_shown_dish_ids`, `GD1–GD8`, `RS1`, `C1–C8`, `R1–R2` | 2 multi-turn edit conversations pass live; LLM-down path verified; 0 injection leaks. |
| **Phase 8** | Step 4 Frontend (`S01`–`S21`) | React + TS + Vite + Tailwind + Radix + TanStack Query, full `DESIGN_SYSTEM.md`, all `S01–S21` connected to real APIs, Playwright + axe-core checks (`360px`/tablet/desktop) | Zero dead buttons, zero mocks in production, Playwright & a11y gates pass. |
| **Phase 9** | Image Asset Pipeline | Generate/source & review 46 base-dish images, run upgraded `scripts/check_images.py` (`46/46` WebP, `3,000/3,000` IDs), wire `image_url` across API & UI | `IMAGE_COVERAGE_REPORT.md` COMPLETE; live food photos & fallback verified. |
| **Phase 10** | Step 4 + 6 (`G1–G3`, Voice, Hinglish) | Authentic SSE tool trace (`G1`), real-history `usual` >=3 orders (`G2`), SSE live tracking + reconnect (`G3`), push-to-talk voice + barge-in (`V1–V4`), Hinglish (`Q2–Q4`) | All `G1–G3`, `V1–V4`, `Q2–Q4`, `EV3–EV4` pass live. |
| **Phase 11** | Step 7 (Group, Time & Weather) | Expiring group invite link + per-member restrictions + owner checkout (`G1–G6`, `GP1–GP4`), IST meal slots + `WeatherAdapter` (`P4`, `EV5`) | Live 2-device group order & weather/time fallback verified. |
| **Phase 12** | Step 8 (Agreed Extras & Optional OAuth) | Favourites/recent searches, saved meals, restaurant comparison (`S16`), informational budget split, in-app notices (`S20`), `require_app_approval` (`AP1`), Tamil-English (if tested), optional ChatGPT OAuth (`M8` only if workspace eligible) | Each extra passes E2E tests; README reflects only verified features. |
| **Phase 13** | Step 5 Security, Rehearsal & Evals | Full `scripts/run_evals.py` (`40` official + `15–20` unseen), 15-task hidden-test rehearsal, full `TRACEABILITY.md` sweep, load/concurrency soak, clean-clone test, 1 real failure/fix story | 0 safety violations; reproducible report; clean-clone & rollback verified. |
| **Phase 14** | Production Deploy & Acceptance | Final production deploy verified through **31 Jan 2027**, live smoke across API/MCP/UI/images/SSE, secret scan, `README.md` + `ARCHITECTURE.md` | Public link & repo verified; owner reviews portal lock/deadline and submits. |
| **Phase 15** | AI Walkthrough Handoff | `docs/WALKTHROUGH.md` (20-min timed run sheet, 15 Q&As, 1 failure/fix story, demo reset), 2 mock walkthroughs | Owner can independently explain & demo every core system. |

---

## 2. Current Verified Baseline (Start of Phase 3)
- **GitHub Public Repo:** `https://github.com/hemeshakthi/twiggy-genie` (`main` at `53fe2d4`).
- **Neon PostgreSQL:** Project `withered-pond-65275481` (`org-long-wind-90930792`, branch `production`), SQLAlchemy sync/async + Alembic (`NullPool`) verified with `SELECT 1`.
- **Gemini Adapter:** Both `GEMINI_API_KEY_PRIMARY` (project `1058818001256`) and `GEMINI_API_KEY_FALLBACK` (project `722745123828`) verified live with `gemini-3.5-flash-lite` primary and `gemini-3.1-flash-lite` fallback (`6/6` baseline tests passing).

---

## 3. Unresolved Owner Decisions (Review Before Entering Later Phases)

No production secrets or paid choices are assumed without owner confirmation at their respective phase:

1. **Deployment Topology Confirmation (Phase 3 Spike):** Proceed with **Vercel** (Frontend + Vercel Python Functions for FastAPI/MCP) + **Neon Free**, falling back to **Render** for FastAPI/MCP (keeping Frontend on Vercel and DB on Neon) if the Phase 3 spike reveals Vercel MCP/SSE incompatibilities. Note: Render free tier sleeps after 15m, so any Render backend fallback would require confirming whether an always-on paid plan (~through 31 Jan 2027) is approved if Vercel Python fails the spike.
2. **Gemini Usage / Billing Ceiling (Phase 7/13):** Two free-tier/AI Studio Gemini keys are configured with quota protection (`gemini-3.5-flash-lite` + `gemini-3.1-flash-lite`, zero-LLM commerce paths, `/api/chat` caps). Confirm if a small spend ceiling or secondary provider (Groq/OpenRouter) is desired if eval + evaluator traffic through 31 Jan 2027 approaches daily limits.
3. **External MCP Client for Phase 6 Live Order:** Confirm which client you have available to test against the live `/mcp` URL (MCP Inspector + **Cursor** or **Claude Desktop**), and in Phase 12 confirm whether you have an eligible Business/Enterprise/Edu **ChatGPT** workspace if you want optional OAuth 2.1 + PKCE (`M8`) enabled.
4. **Food Image Generation Source & Cost Approval (Phase 9):** Approve whether to generate the 46 base-dish 4:3 images using Antigravity's built-in `image-generator` / Gemini image model (note both keys listed `gemini-2.5-flash-image` / `gemini-3.1-flash-image` in `models` — subject to free/paid quota terms) or an external licensed stock source before bulk generation.
5. **Weather Provider Eligibility (Phase 11):** Open-Meteo's free tier specifies non-commercial terms + CC BY 4.0 attribution; confirm Open-Meteo eligibility for your competition demo or approve switching to an alternate provider / time-only mode.
6. **Strict Opening-Hours Config & Deadline Verification (Phase 5 & Phase 14):** Confirm keeping `STRICT_HOURS_ENFORCEMENT=false` (enforcing `is_open=false` while warning on `open_hours`, per Build Plan V3) and verify the submission portal deadline (**26 Dec** vs **27 Dec 23:59 IST**) before final submission lock.
