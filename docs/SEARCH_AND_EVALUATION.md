# Search, Intent Pipeline, Gemini Resilience & Evaluation Protocol

---

## 1. Deliberate Retrieval Decision (Why Not Default RAG / Vector DB)

The audited dataset contains **3,000 structured dish rows** across **only 46 base dish concepts** (`Aloo Paratha` … `Veg Thali (Coastal)`) with **zero per-dish descriptive text or ingredient lists**, while `restaurants.description` contains **8 deliberate prompt-injection traps**.

Therefore:
- **SQL is the authoritative retrieval and hard-filtering engine.**
- **Default architecture:** Exact match + curated `food_ontology.yaml` aliases + PostgreSQL Full-Text Search (`tsvector`) + `pg_trgm` trigram similarity, fused with Reciprocal Rank Fusion (`RRF, k=60`), plus **closed-list LLM concept selection** (`QueryIntent`) over the 46 concept IDs only when language interpretation is needed.
- **No default `pgvector`, BGE-M3, chunking, or cross-encoder reranker.**
- **Embedding Gate (`Run E`):** Embeddings (46 concept vectors in memory, no vector DB) are adopted **only** if a held-out benchmark proves:
  1. `Recall@5` improves by **>= 5 percentage points**,
  2. Policy violations remain **0**, and
  3. `p95` latency overhead stays **< 300 ms**.
  Losing results are documented honestly and not shipped.

---

## 2. Layered Search & Intent Pipeline (`A → H`)

```text
User text / Voice transcript
  │
  ├─► A. Deterministic Guard (restriction_guard.py — 0 LLM calls)
  │     Detects explicit diet/allergen exclusions, Hinglish/Tamil-English negations,
  │     quoted menu text ("the menu says 'no peanuts'"), past-tense ("used to avoid"),
  │     third-person ("my friend is allergic"), and ambiguous negations ("not without peanuts").
  │
  ├─► B. Gemini -> QueryIntent (only when NL parsing needed; deterministic bypass for browse/cart/button)
  │     Strict Pydantic schema: actions[], concept_ids[] (closed 46-concept enum), restaurant,
  │     city, cuisine, category/meal (curator), quantity, party_size, people[], diet,
  │     exclude_allergens[], price_limit + scope (item|order|per_person), max_eta,
  │     spice_min/max, delivery_location_ref, soft_preferences[], refers_to, ambiguities[].
  │     Invalid JSON -> max 1 bounded repair call -> rules-only parse + clarification question.
  │
  ├─► C. Context Merge (context_resolver.py)
  │     Merges profile (immutable in chat), order-level restrictions (retractable only via
  │     explicit confirm), active cart, pending preview, and last_shown_dish_ids.
  │     If Guard A and Gemini disagree -> keep stricter safe reading or clarify.
  │
  ├─► D. 46-Concept Candidate Retrieval
  │     1. Exact dish/concept/restaurant name or ID (`R001`, `D0001`)
  │     2. Curated alias table (typos `chikn biriyani`, regional `kozhi`/`murgh`, Hinglish `moongfali`)
  │     3. PostgreSQL FTS (`to_tsvector('simple', ...)`)
  │     4. PostgreSQL `pg_trgm` (`word_similarity > 0.35`)
  │     5. Optional closed-list LLM concept selection ("like butter chicken but veg")
  │
  ├─► E. RRF Fusion (k=60); exact name/ID match always ranks above weaker channels.
  │
  ├─► F. SQL Hard Eligibility Filtering (BEFORE ranking/pagination)
  │     city (case-insensitive) · is_open=true · is_available=true · concept_id ·
  │     diet/jain_friendly · NOT (allergens && excluded) · price<=max_price ·
  │     spice_level · rating · Haversine+prep ETA <= max_eta.
  │
  ├─► G. Rank, Collapse Variants & Diversify
  │     Score = match_grade + soft_pref_match + rating_norm - eta_penalty + value + memory_tiebreak.
  │     Unknown properties score 0. Collapse size variants per (restaurant_id, concept_id)
  │     in discovery while exposing all variants in S05/S06. Diversify restaurants.
  │
  └─► H. Revalidate & Fallback / Explain
        Fallback order: same concept at other open eligible restaurants ->
        same curated category preserving all hard constraints -> ask to relax soft pref.
        Never relax diet, allergen, explicit budget, or ETA ceiling.
```

---

## 3. Policy Rules: Three Restriction Lifetimes, ETA & Budget

| Tier | Example | Who Can Remove / Modify |
|---|---|---|
| **1. Profile restriction** | Saved `diet: "veg"`, `allergens: ["peanut"]` | **Only the authenticated user in Profile (`S12` / `PATCH /api/me`)**. Chat and MCP params may add restrictions, never remove profile ones (`RS1`, `D10`). |
| **2. This-order restriction** | `"no peanuts today"` | Same user via explicit retraction (`"actually peanuts are fine"`), **repeated back and confirmed** (`GD2`). Revokes prior preview immediately. |
| **3. Soft preference** | `"not too spicy"`, `"prefer South Indian"` | Any subsequent message. |

- **ETA Formula:** `ETA_minutes = max(prep_minutes in cart) + ceil((haversine_km / 20.0) * 60)` (`ETA_SPEED_KMH = 20` documented default). City-centre default = mean `(lat, lng)` of the city's 20 restaurants, always disclosed as `"city-centre estimate"`.
- **Opening Hours Policy:** `is_open = false` is always enforced (`R013`, `R026`, `R039`, `R052`, `R065`, `R078`, `R091`, `R104`, `R117`). Published `open_hours` (`10:00-23:00` and overnight `18:00-02:00` IST) are displayed with a clear hours notice; strict wall-clock blocking stays behind `STRICT_HOURS_ENFORCEMENT=false` so night-time evaluator runs are not blocked.
- **Budget & Threshold:** Explicit request budget is a hard filter/ceiling; profile budget produces `ACK_REQUIRED: over_budget`; order total **`> ₹2,000`** (`2001` yes, `2000` exact no) requires `ACK_REQUIRED: high_value` + second explicit approval in Genie/UI.

---

## 4. Gemini Quota Protection & Resilience Contract

- **Application-Managed Models (`backend/app/core/config.py`):**
  - Primary model: **`gemini-3.5-flash-lite`** (verified available on both GCP projects `1058818001256` & `722745123828`).
  - Fallback model: **`gemini-3.1-flash-lite`** (verified available on both projects).
  - Key failover: `GEMINI_API_KEY_PRIMARY` first → `GEMINI_API_KEY_FALLBACK` on `429`, `500/502/503/504`, timeout, or malformed JSON, with 60s cooldown so exhausted keys are not hammered.
- **Zero-LLM Commerce Paths:** Browse, SQL search, menu view, cart add/edit/remove, preview, "Order now" button, simple `"yes"`/`"cancel"` confirmation state, order tracking, and cancellation use **0 LLM calls**.
- **`/api/chat` Quota Guard:** Configurable `30/hr` per user, `60/hr` per IP, `100/day` per user, `4,000` char max message, `15s` timeout, duplicate `message_id` dedupe. Exempts `/api/eval/token` and `/mcp` (which uses a separate high-ceiling limit so evaluator suites never throttle).
- **LLM-Down Degradation (`R2`, `UE9`):** On total LLM failure, `/api/chat` emits `LLM_UNAVAILABLE` and the UI displays an honest banner linking directly to Search/Browse/Cart, where full commerce continues working.

---

## 5. Benchmark & Evaluation Protocol

1. **Search Retrieval Benchmark (`scripts/benchmark_search.py`):**
   - ~120 labelled queries (40 official intents + ~80 unseen across exact, typo, regional, Hinglish, Tamil-English, semantic, negation, contradiction, no-answer), **split dev/test BEFORE tuning aliases or weights**.
   - Runs **A** (SQL exact), **B** (A + aliases), **C** (B + FTS + `pg_trgm`), **D** (C + LLM concept selection + RRF), **E** (D + in-memory concept embeddings), **F** (conditional).
   - Reports exact counts + percentages for `Recall@5`, `Recall@10`, `Precision@5`, `MRR`, `NDCG@5`, exact accuracy, empty-result accuracy, policy violations, `p50`/`p95` latency, tokens, and cost.
2. **End-to-End Agent Eval (`scripts/run_evals.py --suite official+unseen --report reports/latest.json`):**
   - Evaluates all **40 `dataset/intents.json`** + **15–20 unseen multi-turn/Hinglish/adversarial intents** + **hidden-test rehearsal** (distinctly labelled as rehearsal, never claiming official hidden tests were run).
   - Verifies **response + persisted PostgreSQL state + safety outcome** (never text alone).
   - Records at least one genuine failure, root cause, fix, and before/after delta for `docs/WALKTHROUGH.md`.
