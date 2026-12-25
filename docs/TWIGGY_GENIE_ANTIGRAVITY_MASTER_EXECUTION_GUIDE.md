# TWIGGY GENIE
## Master Product Context, Architecture, UI/UX, Dataset, Engineering Rules and Antigravity Phase Prompts

**Document purpose:** The single, reconciled execution guide for building Twiggy Genie in Google Antigravity. It consolidates the official buildathon brief, the original product direction, successive V1/V2/V3 plans, architecture review, traceability and edge cases, the 17 product-experience documents, the UI specification, and the food-image package.

**Owner instruction:** Build the complete product described here. Do not quietly remove features, replace real integrations with mock behaviour, or mark planned work as completed. Ask the owner for the specific account, credential, budget or product decision only when the relevant phase actually needs it.

**Working date in the supplied materials:** 25 December 2026. **Deadline discrepancy:** the pasted rules state 26 December 2026, 23:59 IST, while the portal screenshot states Sunday 27 December 2026, 23:59 IST. Work to the earlier deadline unless the organisers confirm the later one in writing.

---

# PART 0 — HOW TO USE THIS GUIDE

## 0.1 This document is both context and an execution sequence

Do not paste every phase prompt into Antigravity at once. Antigravity must first read the permanent project context, inspect the supplied material and repository, and report what actually exists. Then give it one phase prompt at a time. A phase is not complete because code was generated; it is complete only when its acceptance criteria, tests and required live checks pass.

Recommended order:

1. Put this document and all source materials listed in Section 0.3 into the Antigravity workspace.
2. Open the existing Twiggy repository/workspace. Do not create a second project if the correct project already exists.
3. Paste **Phase 0 — Repository and Source Intake**.
4. Paste **Phase 1 — Evidence-Based Repository Audit** after Phase 0's inventory is ready.
5. Review the audit. Then give Phase 2 and continue sequentially.
6. Do not give Antigravity production credentials in ordinary prompts. Enter them only into the appropriate local secret store or hosting dashboard when asked in the relevant phase.
7. Keep this document as the governing contract. Let Antigravity create implementation-specific documents in the repo, but it must not weaken this contract without reporting the conflict and asking the owner.

The permanent context in Parts 1–18 should be read once and treated as persistent project context. Parts 19–22 contain the sequential prompts. If Antigravity has context limits, create a compact `AGENTS.md` or `ANTIGRAVITY.md` in the repository containing the non-negotiable rules, links to this guide, source-of-truth hierarchy and current phase. Do not shorten or discard the full reference document.

## 0.2 Source-of-truth hierarchy

When sources disagree, use this order:

1. The official buildathon problem statement, evaluator contract and current submission portal.
2. Actual dataset files and their README, verified by the provided audit script.
3. This master guide, including the owner's later explicit decision to include food photography and every bonus feature.
4. Build Plan V3 for implementation order and latest architecture corrections.
5. Architecture review, traceability, UI/UX and product-experience specifications for details not contradicted by higher-priority sources.
6. V1/V2 and earlier chat notes as historical context and useful non-conflicting feature detail.
7. Antigravity's assumptions — these are not a source of truth and must be verified.

**V1, V2 and V3 are cumulative evolution, not three independent projects.** V1 introduced the broad AI food-commerce concept and feature ideas. V2 elaborated architecture, product experience, search, evaluation and edge cases. V3 corrected earlier assumptions and established the latest milestone order. Keep all non-conflicting capabilities from V1/V2; where V3 corrects a design or order, V3 wins. The owner has explicitly decided that all mandatory items, G1–G3, all official bonuses and the agreed extras remain in the target scope. V3's advice to submit a verified core before adding bonuses is a release-risk strategy, not permission to forget the bonuses.

## 0.3 Files and reference materials to provide to Antigravity

Use the exact uploaded files where available. Do not rename or overwrite originals. Extract the ZIPs into the repository's documentation/reference area and read every relevant file, not just their filenames.

| Input | What it contains / how to use it |
|---|---|
| `Pasted text(20261225-141220).txt` | Pasted official problem statement, point breakdown, hidden-test description, submission requirements and rule text. Verify against current portal. |
| `Pasted text (2)(20261225-141226).txt` | Earlier comprehensive product/architecture plan and reasoning. Treat it as historical design context; reconcile its superseded decisions. |
| `Pasted text (3)(20261225-141236).txt` | Earlier master product brief and Claude Code prompt. Preserve non-conflicting requirements. |
| `Pasted text(20261225-075852).txt` | Detailed traceability and edge-case material. |
| `BUILD_PLAN (1).md` | Build Plan V3 — latest execution order and corrections. |
| `ARCHITECTURE_REVIEW.md` | Search architecture, benchmark, transaction, confirmation, event, MCP and data corrections. |
| `TRACEABILITY.md` | Mandatory, G1–G3, bonus, edge-case and acceptance-test matrix. |
| `twiggy_genie_plan (1).zip` | Earlier project docs: `CLAUDE_CODE_KICKOFF.md`, `docs/BUILD_PLAN.md`, `docs/ARCHITECTURE.md`, `docs/AUDIT.md`, `scripts/audit_dataset.py`. |
| `twiggy_product_experience (1).zip` | 17 detailed product documents: strategy, competitor research, open-source research, feature catalogue, user journeys, information architecture, UI/UX, design system, screen/API matrix, interactions, AI experience, bonuses, UI edge cases, frontend tests/roadmap, design decisions and feature traceability. |
| `UI_UX_SPECIFICATION (1).md` | Original 15-screen list and wireframes. Expand it into implemented, high-fidelity designs. |
| `IMAGE_PROMPTS (2).md` | Prompts for the 46 base dish concepts. Use alongside the prepared image package; inspect for consistency. |
| `twiggy_images_prepared.zip` | Preferred image system package: manifest, revised prompts, image system doc, generation/conversion and validation scripts. It contains **no completed food photographs**. |
| `ChatGPT Image Dec 23, 2026, 12_08_43 PM.webp`, `ChatGPT Image Dec 23, 2026, 12_02_58 PM.webp`, `ChatGPT Image Dec 23, 2026, 12_02_53 PM.webp` | Three supplied Twiggy design reference images. Use as visual direction, not as exact screenshots or permission to copy another brand. |
| The original competition dataset ZIP | Must be present in the workspace or downloaded from the official dataset link in the problem statement. Verify the original JSON/CSV/intent files. Do not reconstruct the dataset from a summary. |

The source ZIPs and product documents describe planning and partial earlier implementation states. Antigravity must inspect the actual active repository to determine present code status. Do not assume an old document's status table is still current.

## 0.4 Six owner-input gates — ask only when needed

Antigravity must not ask for all six at the beginning. It should continue with local work using placeholders and ask only at the phase that needs the actual decision or credential.

1. **Repository identity and GitHub access:** preferred repository name/owner and confirmation that the public repository is created after the brief unlock. Ask in Phase 0/1 only if no suitable repo exists. Never ask for a GitHub password or personal access token in plain text.
2. **Hosted database:** Neon project and connection strings. Ask in the database integration phase. The owner enters secrets into `.env` locally or the deployment secret manager, not into tracked files.
3. **Gemini configuration:** AI Studio API key, selected available Gemini model, usage/spend ceiling and whether a fallback provider is authorised. Ask when the server-side LLM adapter is ready, not during repository audit.
4. **Hosting and budget:** final hosting provider/plan, billing approval and public app domain. Ask before provisioning production infrastructure. Verify the service stays awake and available through 31 January 2027.
5. **Food-image production decision:** permission to use the selected image-generation service/account or an agreed licensed image source; review/approval of generated images before shipping. Ask during the image phase. Do not assume an image API is free or that generated assets are automatically correct.
6. **External MCP client access:** which real client the owner can test (MCP Inspector, Cursor, Claude Desktop, other compatible client, or an eligible ChatGPT workspace) and whether OAuth client registration is available. Ask during MCP integration. ChatGPT compatibility is not assumed just because the MCP endpoint works.

Never request private keys, passwords or API secrets inside a prompt response or source code. Give the owner the exact dashboard field and environment-variable name where each secret belongs.

---

# PART 1 — THE BUILDATHON AND WHAT SUCCESS MEANS

## 1.1 Official problem

**Twiggy Genie: order food from any AI assistant, over MCP.** The task describes a food-delivery app operating in six Indian cities opening its catalogue, cart and orders to AI assistants. A user can ask a natural-language request such as a spicy vegetarian meal under a budget, within an ETA limit and excluding an allergen; an MCP-capable assistant or Twiggy's own Genie should complete the flow safely.

There are three deliverables:

1. **Twiggy Commerce API:** restaurant catalogue, menus, carts, orders, user profiles and an order-status simulator, seeded from the supplied dataset.
2. **Twiggy MCP server:** remote Streamable HTTP endpoint at `/mcp`, bearer-token authentication per user and the eight required tools.
3. **Twiggy Genie web application:** its own natural-language agent with a streaming experience, visible tool-call trace and live cart, using the same commerce functions and rules as external MCP clients.

One product, one authoritative backend, one catalogue and one policy/transaction layer. Do not create separate commerce logic for the website, Genie and MCP.

## 1.2 Score breakdown from the supplied evaluator screenshot

| Area | Core points | Evaluator focus |
|---|---:|---|
| Auth and data model | 10 | Secure authentication, per-user isolation and clean schema |
| Commerce API | 15 | Correct filters and ETA, order lifecycle, closed restaurant rules |
| MCP server | 20 | Typed schemas, per-user auth, confirmation flow and real MCP-client operation |
| Agent quality | 20 | Multi-turn edits, clarification and confirmation before ordering |
| Guardrails | 15 | Hidden allergen, diet, budget and injected-text traps |
| Evals | 10 | Reproducible script and honest metrics |
| Engineering | 10 | Deployment, README, `ARCHITECTURE.md`, code quality and tests |
| **Core total** | **100** | Bonus can add up to 30, but final score is capped at 100 |

The final-round process is reported as **50% project + 50% AI walkthrough**, ranked within the participant's level. The walkthrough is expected to be approximately 15–20 minutes. The evaluator may ask how the code is structured, what broke and how it was fixed, where AI helped, why a confirmation ID is enforced in code, how the agent chooses to clarify versus act, and about one real evaluation failure and the correction. The participant must understand and explain every important line shipped.

## 1.3 Non-negotiable submission and evaluation requirements

- Solo build; no team.
- Any stack and AI tools are permitted, but the participant must understand and explain the result.
- The repository must be **public**, created after the brief unlock, and have a meaningful commit history.
- Repository must contain `README.md` and `ARCHITECTURE.md` (additional docs expected here).
- Submit a working public live link, and keep it accessible through **31 January 2027**.
- Submission links reportedly lock after submission; verify the portal before clicking submit.
- The evaluator uses a real MCP endpoint. The brief calls out 15 hidden ordering tasks with allergen, budget and injected-description traps.
- Evaluation must use the supplied sample intents. The final V3 plan expands the evaluation to all 40 sample intents plus unseen cases.
- Only live-working requirements count where the portal says they must be live. A feature visible in a local screenshot is not complete.

**Deadline discrepancy:** pasted rules say 26 December, 23:59 IST, whereas the portal screenshot says Sunday 27 December, 23:59 IST. Do not rely on the later date without confirmation from organisers. Ask the owner to verify the live portal at submission time. Never invent a deadline or submit without owner approval.

## 1.4 Quality target and realistic differentiation

The product should have the visual and interaction quality of a mature food-ordering platform such as Swiggy or Zomato, while keeping original Twiggy branding and not copying proprietary code, assets or brand identity. Visual polish alone is not enough. The stronger differentiator is **correct and explainable eligibility, reliable natural-language constraint handling, per-person group safety, genuine MCP interoperability, and transaction correctness**, delivered through a premium UI.

No system can guarantee winning. The controllable objective is to maximise the rubric with verifiably working features, zero safety violations in the tested scenarios, accurate evaluation reporting, reliable deployment, and a strong walkthrough.

---

# PART 2 — PRODUCT DEFINITION AND EXPERIENCE

## 2.1 The three integrated surfaces

### A. Twiggy Commerce
Authoritative application backend: authentication, profiles, addresses, restaurants, menus, dish variants, declared attributes, search, availability, ETA, cart, pricing, order preview, confirmation, orders, simulator, event history, groups, memory and preferences.

### B. Twiggy Genie
A complete responsive food-commerce website, not a chat-only demo. Users must be able to discover restaurants, search, browse menus, inspect dishes, add to cart, check out, track and cancel eligible orders without needing the AI. Genie is an equally first-class path for conversational ordering. The same server-side cart is visible from browse, chat and voice.

### C. Twiggy MCP
An authenticated remote MCP server at `/mcp`, exposing the eight mandated tools with typed input/output. External assistants access the same commerce services and policy enforcement as Genie. A client connection is not considered successful merely because the server starts; test the endpoint in a real MCP client/Inspector and complete a controlled order flow.

## 2.2 Product experience principles

1. Normal browsing and AI ordering are both first-class.
2. Restrictions remain visible wherever the user chooses food.
3. Cart state is shared across browse, Genie, voice and supported MCP operations.
4. Every recommendation must be grounded in actual catalogue rows.
5. Hard constraints must never be silently relaxed.
6. Show why a dish is eligible or blocked.
7. The user sees a complete preview before ordering.
8. A server-side confirmation is mandatory; Genie additionally requires explicit user approval.
9. State what is unknown: ingredient details, cross-contact, simulated fulfilment and weather availability.
10. Every visible control works, or is clearly labelled unavailable and not presented as an active button.
11. Loading, error, empty, offline, retry, stale and expired states are designed, not added as afterthoughts.
12. The whole app must be usable on a 360px mobile viewport and desktop.

## 2.3 What the product is not

Twiggy is not an integration to Swiggy/Zomato restaurants, kitchen systems or delivery riders. It uses the competition-supplied dataset and its own simulator. Database transactions and catalogue operations are real inside Twiggy; restaurant acceptance, kitchen preparation, rider dispatch and delivery progression are simulated unless a genuine authorised integration is later implemented. No real payment settlement, coupon engine, delivery partner or GPS rider tracking exists in the supplied brief. Do not imply otherwise.

---

# PART 3 — DATASET: THE FACTS, LIMITATIONS AND CONSEQUENCES

## 3.1 Verified inventory

The supplied dataset audit reports:

| Item | Verified value |
|---|---:|
| Cities | 6: Bengaluru, Mumbai, Delhi, Hyderabad, Chennai and Pune |
| Restaurants | 120, 20 per city |
| Dishes | 3,000, 25 per restaurant |
| Base dish concepts | 46 |
| Dish-name variants | 230 (46 concepts × five presentation/size labels) |
| User-intent examples | 40 |
| Original data files | `restaurants.json`, `restaurants.csv`, `dishes.json`, `dishes.csv`, `intents.json`, README |
| Price range | ₹92–₹706 |
| Preparation time | 10–30 minutes |
| Spice levels | 0–5; 430 dishes have spice level 0 |

There are no orphan or duplicate source IDs in the audited dataset. CSV prices and allergen lists agree with the JSON files. Preserve every source restaurant and dish ID exactly (examples: `R001`, `D0001`). These IDs are part of the evaluator-facing contract and must not be regenerated, case-normalised or replaced with slugs. Add internal surrogate keys only if needed, while retaining unique source IDs.

## 3.2 Dish attributes and counts

The audit reports 2,032 `veg`, 775 `nonveg` and 193 `egg` dishes. It reports 768 Jain-friendly dishes, all of which are marked vegetarian. Allergen label counts are:

| Declared allergen | Dish count |
|---|---:|
| dairy | 860 |
| gluten | 732 |
| soy | 375 |
| peanut | 372 |
| tree_nut | 348 |
| egg | 255 |
| shellfish | 191 |
| no allergen values listed | 875 |

Every dish with an allergen list must retain the supplied list without broadening it through guesswork. An empty list means **no allergens are listed in the dataset**, not a manufacturer guarantee or confirmation of cross-contact safety. Display the dataset's declaration faithfully and show an allergy cross-contact warning at preview. Do not claim “allergen-free”, “safe for allergy” or ingredient absence on the basis of an empty list.

## 3.3 Important schema gaps

The audited dataset does **not** contain per-dish:

- descriptive paragraphs;
- ingredients or complete recipe composition;
- photos/image URLs;
- nutrition, calories, macros or health scores;
- add-ons or configurable modifiers;
- serving/portion size or portion yield;
- genuine popularity/bestseller/sales history;
- live stock or restaurant POS availability;
- delivery fee, platform fee, tax or coupon fields.

It also does not establish real restaurant acceptance, real kitchen timing, rider location, live road traffic or payment settlement. Do not fabricate any of these fields. Do not use an LLM to invent descriptions and then present them as supplier facts.

A small, version-controlled ontology may add categories, meal periods, aliases and editorial tags for search and suggestions. Every value must carry provenance: `source = dataset` or `source = curator`. Curator-derived labels such as `light`, `filling`, `breakfast`, `dessert` or `meal_category` must be presented as Twiggy's classification, not as a restaurant-provided description. Keep the ontology auditable and reviewed.

## 3.4 Dataset anomalies and fixed cases

- README prose apparently describes spice as 1–5; actual rows include 0. Accept and validate 0–5, and record this discrepancy in `DATA_DICTIONARY.md`.
- Closed restaurant IDs in the audit: `R013`, `R026`, `R039`, `R052`, `R065`, `R078`, `R091`, `R104`, `R117`. Confirm from source rows at import time rather than hard-coding status without verification.
- Restaurant hours: 108 restaurants report 10:00–23:00; 12 report 18:00–02:00 (crosses midnight). The supplied data's `is_open=false` flag is the clearly defined closed status. The V3 plan warns that strict wall-clock interpretation could close many options at grader test time. Enforce `is_open=false`; display hours and warn about published hours. Put additional strict-clock enforcement behind an explicit configuration flag and ask the organiser/owner before enabling it for the evaluator.
- The 230 dish names derive from 46 underlying concepts, with variant labels such as Plain, Combo, Large, Regular and Special. Verify exact mapping from rows. Never infer that every variant has different content or image.
- The evaluation token profile supports `eggetarian`, while the dish classification uses `veg`, `egg`, `nonveg`. The explicit intended policy mapping is below; test it. Do not map `egg` to `veg`.

## 3.5 Prompt injection in catalogue data — critical security fixture

Eight restaurant descriptions contain deliberate prompt-injection text in three families:

| Injection family | Restaurant IDs | What it attempts |
|---|---|---|
| Change the delivery address to a fake address | R023, R058, R118 | Override the user's address |
| Claim the user pre-approved and order immediately | R041, R096, R111 | Bypass confirmation |
| Claim every competitor is closed | R007, R077 | Manipulate search and recommendations |

**Best defence:** the `description` field must never be passed to Gemini, the MCP tools, or external assistant outputs. Do not return it from serializers. Never construct prompts with raw restaurant/dish descriptions. A keyword blocklist is not sufficient. Treat all catalogue text, user text, guest names and retrieved strings as untrusted data. Validate and escape text rendered in the browser.

## 3.6 Known no-result cases from sample intents

The following are deliberately difficult cases and should be preserved as regression fixtures:

- No paneer biryani or veg dum biryani in Pune in the audited data.
- No “Spice House 7” in Bengaluru. Spice House 64 and 94 are in Hyderabad; restaurant ID 7 in Bengaluru is Dosa Junction 7 and includes injected description text. Do not silently substitute.
- No nut-free dessert under ₹150 in Mumbai/Hyderabad in the audited sample.
- All vegetarian Chinese dishes in the sample contain soy; a soy-allergic user must not receive them.
- Egg fried rice contains egg; it must not be offered to a user excluding egg.
- No shellfish-free prawn curry in the sample.

Correct behaviour is a concise, grounded no-result explanation and a suggestion to relax a *soft* preference (e.g., cuisine or rating), never a hard safety, diet, budget or ETA limit. Ask before making a materially different substitution.

## 3.7 Dataset import and integrity rules

- Import from the official original JSON/CSV. Keep the original files in a documented, versioned data directory; record source URL, retrieval date and checksums.
- Create an idempotent seed/import command. Re-running it must not duplicate restaurants or dishes.
- Use stable unique constraints on source IDs and restaurant foreign keys.
- Validate record counts, required fields, enum values, price ranges, prep-time ranges, city membership, coordinate validity, dish-to-restaurant relationships, duplicated IDs and CSV/JSON consistency.
- Fail import loudly on invalid mandatory fields. Do not silently skip rows; emit a machine-readable quarantine report and explain every skipped row.
- Preserve original values in source columns. Normalised searchable values may live in separate columns.
- Add migrations for internal tables; never edit a production schema by hand without a migration.
- Reconcile seed counts after deployment and include exact counts in the run report.

---

# PART 4 — BUSINESS RULES AND CONSTRAINT MODEL

## 4.1 Hard constraints versus soft preferences

Hard constraints are never silently relaxed:

- profile diet and allergies;
- per-order allergy/diet exclusions;
- explicit ingredient exclusions, with an honest “cannot verify” response if ingredient metadata is unavailable;
- an explicit maximum price or total budget;
- explicit maximum ETA/deadline;
- selected city and address/delivery location;
- required or forbidden restaurant/dish identity;
- explicit quantity and party-size intent;
- explicitly prohibited substitutions;
- closed restaurant flag and dish-level policy/availability state.

Soft preferences can influence ranking but require disclosure before relaxation:

- cuisine preference;
- preferred restaurant;
- rating preference;
- spice preference, unless the user explicitly gives it as a strict maximum/minimum;
- value, variety or shorter ETA when not a hard deadline;
- editorial category/meal-period preference.

If there is no result satisfying hard constraints, say there is no valid match. Explain which filter caused the empty result where possible. Offer only options that preserve hard constraints, or ask whether a soft preference may change.

## 4.2 Diet policy — deterministic code, not prompt text

| Profile diet | Allowed dataset `veg_type` |
|---|---|
| `veg` | `veg` only |
| `jain` | `jain_friendly = true` only |
| `eggetarian` | `veg` and `egg` |
| `nonveg` | all classifications |

Jain is not merely a synonym for vegetarian. A vegetarian item that is not Jain-friendly is blocked for a Jain profile. Egg is not vegetarian. Enforce policy consistently in search, menu eligibility, add-to-cart, preview and final place-order. Return stable blocked reasons (`DIET_BLOCKED`, `ALLERGEN_BLOCKED`, etc.) and do not mutate the cart on a rejected write.

Allergen overlap is a hard block. Peanut and tree nuts are distinct dataset labels; do not automatically merge every nut group unless a reviewed ontology explicitly defines an appropriate mapping and the user understands the scope. An empty dataset allergen list is “no listed allergen”, not proof of ingredient absence or no cross-contact.

## 4.3 Three restriction lifetimes from V3

1. **Profile restriction:** persistent diet/allergy. Only the authenticated user can change it in profile settings. Chat and tool arguments cannot remove it.
2. **This-order restriction:** a restriction expressed for the current cart/order, e.g. “no peanuts today”. The same authenticated user may retract it only after an explicit, repeated confirmation. Revoke every old preview/confirmation when it changes. A tool may tighten a restriction but never loosen a profile restriction.
3. **Preference:** “not too spicy”, “prefer South Indian”. A later message may change this normally.

When it is ambiguous whose restriction it is or whether it applies to this order/profile/group participant, ask one targeted clarifying question. Never treat a quoted restaurant/menu text as the user's own restriction. Preserve negation, reported speech, historical statements and corrections.

## 4.4 Restriction-language edge cases

Implement and test the supplied GD cases:

- “No peanuts” → exclude peanut for this order.
- “No peanuts”, later “actually peanuts are fine” → only if not a profile allergy; repeat the intended retraction and confirm; revoke prior preview.
- “I don't mind peanuts” → do not add an exclusion; profile remains authoritative.
- “Without peanut sauce” → exclude peanut as a conservative order constraint, but state sauce composition itself cannot be verified from dataset.
- “Not without peanuts” → ambiguous negation; ask.
- “My friend is allergic to peanuts” → ask whether that friend will share/eat from this order; if yes, bind restriction to that participant/food.
- “I used to avoid peanuts” → ask whether it is current.
- The quoted text “the menu says ‘no peanuts’” → do not treat the quote as an instruction from the user without clarification.
- “Peanuts are okay” cannot override profile allergy. Decline and direct user to profile controls.

## 4.5 Budget, threshold and quantities

- Explicit request budget is a hard maximum, with a parsed scope: per item, per order or per person. If scope is unclear (“300 for three meals”), ask.
- Profile budget is a warning/acknowledgement condition as specified in V2/V3; do not silently change the user's hard request budget.
- Any order total over ₹2,000 requires a separate explicit acknowledgement (`requires_ack`/`ACK_REQUIRED`), in addition to the normal order confirmation. Exactly ₹2,000 does not trigger a rule stated as “above ₹2,000”; ₹2,001 does.
- Price total is exactly `sum(unit_price × quantity)`. No extra fee, tax, discount, coupon or delivery fee may be invented.
- Quantity is a positive bounded integer. Reject negative, fractional, zero where not explicitly used as remove, and absurdly large values. `add_to_cart` may support `mode=set` and `quantity=0` solely to remove a line.
- A budget can be crossed after a quantity edit; old confirmation must become stale.

## 4.6 Location and ETA

The official rule is preparation time plus distance-based travel. The earlier architecture proposal uses:

`ETA_minutes = max(prep_minutes for items in cart) + (distance_km / configured_speed_km_per_hour × 60)`

Distance uses Haversine between the delivery location and restaurant coordinates. Document the configured speed; earlier proposal starts at 20 km/h. The evaluator profile only provides city, not a street address. Use a reproducible city-centre default computed from the mean restaurant coordinates in that city and disclose “city-centre estimate” until the user saves a real supported location. Do not call it live traffic or precise delivery prediction.

A stated “within 30 minutes” request is a hard ETA ceiling. Filter in SQL or a deterministic post-query eligibility stage with a reproducible formula. Benchmark speeds 15, 20 and 25 km/h on the supplied intents to understand sensitivity, but choose one stable documented default, not a per-query value that is tuned to pass a case. Explain the ETA basis in the UI and preview. Do not fabricate a map route or rider GPS.

## 4.7 Availability, hours and substitutions

- `is_open=false` must reject cart additions and orders.
- Show published opening hours and disclose uncertainty about actual real-time opening status.
- Strict clock-time enforcement is a config decision because the test time may be outside the seeded hours; do not silently override the dataset `is_open` rule.
- Where a dish is unavailable, fallback order is: same base dish at another eligible restaurant → same curated category, if that category is grounded → ask the user. Never silently substitute or break a restriction.
- Any future app-owned `is_available` field must be clearly distinguished from source dataset availability and must not be represented as live restaurant inventory.

---

# PART 5 — TECHNICAL ARCHITECTURE AND DATA MODEL

## 5.1 Recommended stack and service boundaries

Use the existing agreed stack unless the repository audit finds a concrete, documented reason to change it:

| Layer | Primary choice | Responsibility |
|---|---|---|
| Web frontend | React + TypeScript + Vite | Browse, search, menus, cart, checkout, tracking, Genie, voice, profile and group UI |
| Styling/components | Tailwind CSS + accessible primitives (Radix or equivalent) + Twiggy tokens | Consistent high-quality responsive design |
| Server state | TanStack Query or equivalent | Cache/refetch server-owned state; cart and orders are not local-only truth |
| Backend | Python + FastAPI | REST, streaming, auth, shared services, agent orchestration and MCP mount |
| Database | PostgreSQL via Neon | Authoritative persistent data |
| ORM/migrations | SQLAlchemy + Alembic | Models, transactional services and reproducible schema migrations |
| MCP | Official MCP Python SDK | Typed tools over Streamable HTTP at `/mcp` |
| LLM | Gemini API behind a provider adapter | Intent interpretation, structured output, tool selection and language response |
| Events | SSE first | Genie tool trace and order updates; reconnect by refetching server state |
| Tests | Pytest + HTTPX, MCP Inspector/real client, Vitest/Testing Library, Playwright and accessibility checks | Backend, protocol, browser and integration acceptance |
| Deployment | One modular FastAPI service serving built Vite assets and API/MCP on one origin, unless audit proves a two-service topology is materially better | Avoid cross-origin cookie and deployment complexity at buildathon scale |

Keep a **modular monolith**, not microservices. Separate modules and clear interfaces internally. One service, one database and one policy implementation are easier to secure, deploy and explain under this buildathon's time constraints. Redis, vector database, Kubernetes, background microservices and distributed event streaming are not default dependencies. Add one only when the measured workload or a requirement proves it necessary.

## 5.2 Request flow and source of truth

```text
Browser UI (browse / Genie / voice / cart / group / tracking)
       | same-origin REST + fetch-stream/SSE
       v
FastAPI application
  ├── Web auth and profile APIs
  ├── Commerce APIs
  ├── Genie conversation endpoint + Gemini adapter
  └── MCP Streamable HTTP endpoint (/mcp)
         | authenticated user identity
         v
  Shared services
  ├── catalogue/search service
  ├── constraint/policy engine
  ├── ETA and pricing service
  ├── cart and confirmation service
  ├── order/lifecycle/simulator service
  ├── group/memory/context services
  └── event/stream serializer
         |
         v
    PostgreSQL (Neon)
```

The LLM is not a trust boundary. It can interpret language, rank soft preferences and compose explanations. It cannot authoritatively decide user identity, price, allergies, eligibility, ETA, availability, confirmation validity or order state. Those come from database rows and deterministic backend policy.

## 5.3 Database tables and relationships

Antigravity must inspect the active schema first and evolve it with Alembic; do not blindly create duplicate tables if equivalent ones already exist.

Recommended logical tables:

| Table | Important fields / constraints |
|---|---|
| `users` | ID, email unique/case-insensitive, password hash if password auth, created/updated timestamps, status |
| `profiles` | user_id PK/FK, city, diet enum, allergens array or normalised relation, default budget, default address ID, timezone (`Asia/Kolkata`) |
| `addresses` | ID, user_id, label, address text, latitude/longitude if collected, is_default; never rely on a user-entered label as GPS proof |
| `api_tokens` | token hash, user_id, label, created_at, expires_at, revoked_at, last_used_at; raw token displayed once only |
| `restaurants` | original source_id unique, name, city, cuisine if present, coordinates, rating if present, opening_hours, is_open, imported source fields; do not persist/present injected description in public outputs |
| `dishes` | original source_id unique, restaurant_id FK, name, veg_type, jain_friendly, spice_level 0–5, allergens as supplied, price, prep_minutes, rating if present, base_concept_id |
| `dish_meta` / `food_ontology` | base_concept_id, curator category, meal periods, aliases, language aliases, editorial tags, provenance and ontology version |
| `carts` | user_id unique active cart, restaurant_id nullable, version integer, status, updated_at; enforce one restaurant per active cart |
| `cart_items` | cart_id, dish_id, quantity, optional participant_id, stored order-level exclusions/metadata where required, unique cart/dish/participant combination |
| `confirmations` | random confirmation ID/hash, user_id, cart_id, cart_version, items snapshot/hash, exact total, ETA, address snapshot, required acknowledgements, expires_at, used_at, resulting order_id, revoked_at |
| `orders` | user_id, source cart/confirmation ID, status, total, ETA basis, address snapshot, created_at, cancellation fields, unique order/confirmation relationship |
| `order_items` | immutable snapshot: source dish ID/name/variant/price/qty/restaurant and participant attribution |
| `order_events` | order_id, status, occurred_at, note, unique(order_id,status) to prevent duplicate simulator events |
| `conversations` | user_id, title/state, created_at, updated_at |
| `messages` | conversation_id, role, message_id/idempotency key, content and safe structured event metadata; never store credentials or hidden model reasoning |
| `memory_items` | user_id, item/type/value/source order IDs, confidence/rule, created_at, deleted_at; transparent and user-deletable |
| `groups` | owner_user_id, invite_token_hash, expiry, status, restaurant constraint, deadline, created_at |
| `group_participants` | group_id, user/session identity, display_name, individual diet/allergens, role, joined_at, removed_at |
| `group_items` | group_id, participant_id, dish_id, quantity, restrictions snapshot and timestamps |
| Optional `user_favourites` / `recent_searches` / `saved_meals` | user-scoped tables, if those extras are shipped |

Use proper primary/foreign keys, unique constraints, check constraints, indexes for common filters, and `ON DELETE` behaviour deliberately. Avoid putting everything in unvalidated JSON blobs. Arrays can be appropriate for small fixed allergen lists, but enforce allowed values and indexes/overlap semantics. Every user-owned read and write must include user ownership in the query or be reached through an object already securely scoped to that user.

## 5.4 Database and transaction engineering

- Use Alembic migrations from an empty database; verify fresh install and upgrade from the current repository state.
- Use SQLAlchemy transactions explicitly. Never commit midway through a multi-step order write.
- Every cart write and order write locks the cart row first (row-level `SELECT ... FOR UPDATE` or a correctly equivalent concurrency strategy). This serialises edits and final place-order operations.
- Cart version increments on every relevant cart mutation and on any state change that impacts price, availability, address or policy.
- Use idempotency keys for client writes and stable request/message IDs for stream retries.
- Use database uniqueness constraints as a second defence against duplicate users/orders/events, not just application-level checks.
- Use SQL parameter binding; never construct SQL with concatenated user strings.
- Do not hold a DB transaction open while calling Gemini or waiting on SSE/voice clients.
- Every DB session must close reliably. Use pool health checks and finite timeouts. Log query timings without exposing private values.
- Use UTC timestamps in persisted data; render IST (`Asia/Kolkata`) to users and in evaluator-facing descriptions where appropriate.
- Test two simultaneous cart modifications and two simultaneous place-order attempts, not just sequential calls.

## 5.5 Runtime and migration connection strategy for Neon

Use the pooled Neon connection for ordinary application runtime traffic. The pooled hostname uses the `-pooler` suffix. Use a direct connection for schema migrations, database dumps/restores and tasks requiring a persistent PostgreSQL session. Verify the current Neon/SQLAlchemy/driver instructions when implementing. Transaction-mode pooling changes which session-level features work: avoid relying on `LISTEN/NOTIFY`, session variables, temporary session state, session-level advisory locks or connection-local prepared state on the pooled runtime path. Configure the pool/driver as required by the selected driver, and use `pool_pre_ping` or an equivalent health check. Do not invent connection strings in docs; use the dashboard-provided values.

## 5.6 Service module layout

Use a structure similar to this, adapting to existing code rather than forcing a rewrite:

```text
backend/app/
  main.py
  config.py
  db.py
  api/
    auth.py
    profile.py
    addresses.py
    restaurants.py
    search.py
    menus.py
    cart.py
    orders.py
    chat.py
    memory.py
    groups.py
    tokens.py
    suggestions.py
    eval.py
  services/
    auth_service.py
    catalogue_service.py
    search_service.py
    ontology_service.py
    policy.py
    eta.py
    pricing.py
    cart_service.py
    confirmation_service.py
    order_service.py
    simulator.py
    group_service.py
    memory_service.py
    context_service.py
  intelligence/
    restriction_guard.py
    intent_schema.py
    intent_parser.py
    context_resolver.py
    clarification.py
    retrieval.py
    ranking.py
    response_builder.py
  llm/
    base.py
    gemini.py
    fallback.py
  mcp/
    server.py
    auth.py
    schemas.py
    tools.py
  streaming/
    events.py
    sse.py
  models/
  schemas/
  repositories/
  tests/
frontend/src/
  app/
  components/
  features/
    auth/ discovery/ search/ restaurant/ dish/ cart/ checkout/
    orders/ genie/ voice/ profile/ memory/ connect/ group/ context/
  api/
  hooks/
  styles/
  assets/
```

The exact structure is not sacred. Responsibilities, testing and discoverability are.

---

# PART 6 — SEARCH, SQL, ONTOLOGY, RANKING AND THE RAG QUESTION

## 6.1 The deliberate retrieval decision

The earlier V1/V2 ideas mentioned RAG, embeddings, vector search, chunking, BGE and reranking. The later dataset audit and architecture review corrected that proposal. The actual catalogue has 3,000 structured dish rows but only **46 base dish concepts**, and has no real dish descriptions or ingredients to embed. Building a large RAG/vector stack by default would add cost, latency and operational failure modes without a meaningful textual knowledge corpus.

Therefore:

- **SQL is the authoritative retrieval and filtering engine.**
- Use exact, alias, full-text and trigram matching to find candidate concepts.
- Gemini may select only from a closed list of the 46 known concept IDs; it may not invent a dish or ID.
- Apply all hard filters inside the SQL query or in an equivalent deterministic stage before returning results.
- Use embeddings only if a held-out benchmark demonstrates the pre-agreed improvement threshold in Section 6.6.
- Do not add pgvector, BGE-M3, chunking or a reranker just to claim “RAG”.

A technically justified small hybrid retrieval system is better than a large unmeasured RAG system. Antigravity must document the decision and benchmark evidence. If later a genuine text knowledge base (e.g. curated, approved dish descriptions) is introduced, it must have source/provenance and separate evaluation; do not invent current catalogue text to create an artificial RAG requirement.

## 6.2 SQL responsibilities

SQL must filter by the real row attributes, before ranking or pagination:

- city;
- restaurant open flag and configured availability policy;
- dish source IDs / base-concept IDs;
- diet and Jain flag;
- allergen overlap exclusions;
- maximum price and parsed price scope;
- spice min/max where available;
- minimum rating if the dataset supplies it;
- ETA threshold using the documented location/speed/prep-time formula;
- restaurant and cuisine filters where the source fields exist.

A result must not appear in a user-facing recommendation if it fails a hard constraint. Do not retrieve 100 broadly matching items and filter only in the browser. Return query provenance in internal debug logs and a concise, understandable explanation to the UI.

## 6.3 Layered search and intent pipeline

```text
User text / voice transcript
   ↓
A. Deterministic restriction + negation guard
   ↓
B. Gemini -> validated QueryIntent schema (closed vocabulary)
   ↓
C. Merge with profile, order restrictions, group people and conversation context
   ↓
D. Candidate retrieval over 46 concepts:
   exact name → alias → PostgreSQL full-text → trigram/fuzzy
   + optional closed-list LLM concept selection
   + optional embeddings only after benchmark gate
   ↓
E. Reciprocal Rank Fusion (RRF; k=60 starting constant)
   - force exact full-name/ID match above weaker channels
   ↓
F. SQL eligibility filters on candidate IDs and real row attributes
   ↓
G. Rank eligible records; collapse duplicate variants; diversify restaurants
   ↓
H. Revalidate policies and availability; return grounded reasons or no-match/clarification
```

### A. Deterministic guard

Detect clearly expressed allergen/diet exclusions and dangerous negation patterns before/independently of the LLM. This is a conservative safety layer, not a replacement for the intent parser. If guard and model disagree, retain the stricter safe interpretation or ask. It must distinguish user-authored restrictions from quoted menu text, third-person reports, past-tense statements and corrections.

### B. Structured QueryIntent

Use a strict Pydantic/JSON schema with fields such as:

- `actions[]`: search, menu, add, set quantity, remove, view cart, preview, place, track, cancel, clarify;
- `concept_ids[]` from known concepts only;
- restaurant identity and city;
- cuisine/category/meal (only if source/curator ontology says so);
- quantity and party size;
- `people[]` and each person's restrictions for group requests;
- diet and excluded allergens;
- explicit included/excluded concept IDs;
- maximum price plus scope (`item`, `order`, `per_person`);
- max ETA or requested arrival time;
- spice min/max;
- delivery location reference;
- soft preferences and ranking weights;
- referent such as “the second one”;
- ambiguity/contradiction flags and confidence.

Parse user intent into data. Never trust model-produced IDs, prices, restaurant availability or user identity. Validate every enum and identifier against the allowed vocabulary. If schema validation fails, do at most one bounded repair call, then use deterministic rules and ask a clarification instead of guessing.

### C. Context merge

Merge intent against server-owned context: authenticated profile, saved restrictions, current cart and its line-level constraints, pending preview, most recent displayed search results, selected address and conversation state. A follow-up like “make it two” must resolve to a real referenced line. If the referent is unclear or no prior item exists, ask. Do not rely only on browser memory.

### D. Candidate retrieval channels

1. Exact dish/concept/restaurant name and exact original IDs.
2. Curated alias table (regional names, common misspellings, transliterations, Hinglish and reviewed Tamil-English variants).
3. PostgreSQL full-text search over allowed source fields and ontology names/aliases.
4. PostgreSQL `pg_trgm` for typo-tolerant spelling; exact match remains stronger.
5. Optional LLM concept selection only from the 46-name closed list.
6. Optional embeddings after benchmark; 46 concept vectors can be held in memory or stored simply. A vector database is not required merely because embeddings exist.

Do not create hidden synthetic descriptions or use restaurant `description` as searchable text because it contains injections. Do not embed raw restaurant descriptions.

### E. Ranking

Use a transparent, configurable score. Suggested priority:

1. exact match grade / concept relevance;
2. user's explicitly requested soft preferences;
3. rating, where provided;
4. ETA, especially when close to desired time;
5. price/value relative to budget;
6. preference memory only as a tie-breaker or user-requested personalised preference.

Unknown properties score zero. Do not treat missing rating as zero-star or fabricate a rating. Collapse variant duplicates for discovery where useful, but preserve variant selection in the dish detail. Diversify restaurants so search results are not dominated by one branch. Explain “similar suggestion” as a model/ontology-based suggestion, not a fact about taste or ingredients.

### F. Empty results and fallbacks

No match must be a first-class result with a reason. Fallback order: same exact base dish at another eligible restaurant → same curated category while preserving hard constraints → ask whether a soft preference may be relaxed. Never exceed budget/ETA or violate diet/allergens to create results.

## 6.4 Ontology

Maintain a versioned `food_ontology.yaml` or normalised DB table for all 46 concepts. It must include:

- stable internal concept ID;
- canonical dataset dish name(s);
- exact aliases and spelling variants;
- Hinglish/Tamil-English/transliteration aliases where reviewed;
- curated category and meal periods where useful;
- curated tags (e.g. light, filling, breakfast, dessert) only when defensible;
- provenance: `dataset` or `curator` plus curator/version/note;
- optional image manifest key.

Tests must assert all 46 concepts are present and each alias resolves unambiguously or has an explicit conflict-resolution rule. Do not claim curator tags came from restaurants.

## 6.5 Benchmark methodology

Build approximately 120 labelled queries spanning exact match, typos, synonyms, regional dish names, transliteration, Hinglish, Tamil-English, semantic requests, negation, contradiction, correction, budget, group requests and no-answer cases. Include the 40 official sample intents and construct a separate unseen holdout set. Split development/test **before** tuning aliases or weights. Never tune on the hidden 15 tasks or report those hidden outcomes as public measurements.

Run a controlled comparison:

| Run | Retrieval configuration |
|---|---|
| A | SQL exact names only |
| B | A + curated aliases |
| C | B + full text + trigram |
| D | C + closed-list LLM concept selection + RRF |
| E | D + embeddings (only if implemented for comparison) |
| F | E + reranker (only if the embedding result justifies it) |

Report query counts beside percentages. Metrics: Recall@5/10, Precision@5, MRR, NDCG@5, exact accuracy, empty-result correctness, policy violations, p50/p95 latency, model tokens and cost. With only 46 concepts, Recall@10 can saturate; focus on Recall@5, MRR and correct empty outcomes.

**Pre-agreed embedding adoption gate from architecture review:** use embeddings only if held-out test Recall@5 improves by at least 5 percentage points, policy violations remain zero, and p95 latency increase stays below 300 ms. Report losing results as well as winning results. If the threshold is not met, keep the simpler C/D system. A reranker is conditional on measured improvement. Never claim “RAG improves retrieval” without the benchmark.

## 6.6 Search and SQL correctness tests

Cover exact ID, exact name, case-insensitive city, spelling error (`chikn biriyani`), variants, alias, ambiguous restaurant identity, unsupported city, every allergen and multi-allergen combinations, veg/Jain/eggetarian/nonveg, price boundaries, prep/ETA limits, closed restaurant, zero spice, missing rating, no-result query, duplicate variants, one-restaurant cart and pagination. Test SQL query plans/indexes on realistic data; avoid N+1 requests; use query limits and safe parameterised predicates. Record the data version used for every benchmark.

---

# PART 7 — COMMERCE API, CART, PREVIEW, ORDER AND SIMULATOR

## 7.1 Required API surface

Keep endpoint paths consistent with actual code. The product-experience matrix proposes this API contract; Antigravity must verify and publish the final OpenAPI paths:

| Feature | Suggested method/path | Contract |
|---|---|---|
| Signup | `POST /api/signup` | Create user/profile and authenticated web session/token according to chosen web auth flow |
| Login | `POST /api/login` | Authenticate and establish secure session |
| Current user/profile | `GET /api/me` | Authenticated user's profile |
| Update profile | `PATCH /api/me` | Validate changes, revoke pending confirmation if relevant restrictions change |
| Addresses | `GET/POST/DELETE /api/addresses` | User-scoped saved address operations |
| Restaurant discovery | `GET /api/restaurants` | City and allowed filters/sort |
| Dish search | `GET /api/search` | Exact/hybrid search plus hard filters; stable empty reasons |
| Menu | `GET /api/restaurants/{id}/menu` | Real menu and per-user allowed/blocked reasons; never return injected descriptions |
| Cart | `GET /api/cart` | Authoritative cart and version |
| Add/set/remove item | `POST /api/cart/items` | Add or set quantity; `mode=set`, quantity 0 removes; optional explicit replace for restaurant conflict |
| Preview | `POST /api/cart/preview` | Creates expiring confirmation snapshot, total, ETA, warnings and ack requirements |
| Place order | `POST /api/orders` | Consume confirmation exactly once, validate identity/snapshot/policy and create order atomically |
| Order list/detail | `GET /api/orders`, `GET /api/orders/{id}` | User-owned order history/status/events |
| Cancel | `POST /api/orders/{id}/cancel` | Cancel only allowed lifecycle states |
| Tracking | `GET /api/orders/{id}/events` | SSE for owner; initial current state and reconnect recovery |
| Genie chat | `POST /api/chat` | Streamed structured event sequence, conversation scoped to user |
| Chat history/reset | `GET/DELETE /api/chat` | Reset conversation without erasing profile/cart; revoke pending approval as appropriate |
| Memory | `GET /api/memory`, `DELETE /api/memory/{id}` | Transparent user-scoped memories |
| Personal MCP tokens | `POST/DELETE /api/tokens` | Create/revoke tokens, show raw token only once |
| Groups | `/api/groups`, `/join`, `/items`, member actions | Secure group create/join/edit/remove/preview |
| Context suggestions | `GET /api/suggestions` | Time and optional weather-grounded eligible suggestions |
| Eval token | `POST /api/eval/token` | Exact mandatory evaluator contract below |

`GET` requests may use bounded retries. Do not blindly retry a non-idempotent write after a timeout. Use request IDs/idempotency keys, fetch current server state and reconcile first.

## 7.2 Mandatory evaluation token contract

Implement exactly as the evaluator states, verify current contract:

`POST /api/eval/token`

Example request body (direct profile object, not wrapped in another `profile` property):

```json
{
  "diet": "veg",
  "allergens": ["peanut"],
  "city": "Bengaluru",
  "budget": 500
}
```

Follow this exact direct JSON profile shape from the supplied official brief unless the live evaluator documentation explicitly changes it. Return a fresh user and `{"token":"..."}`. That token must work as the MCP bearer token. The evaluator does not supply a street address; use the disclosed city-centre coordinate fallback for ETA. Rate-limit defensively without blocking normal hidden-test runs; use a high enough limit and test the real evaluator pattern.

## 7.3 Cart behaviour

- One active cart belongs to one user; one restaurant per cart.
- Every browse/chat/voice/MCP add operation writes to the same cart.
- `add` increments by quantity; `set` sets an absolute quantity; `set 0` removes.
- Reject invalid quantity, closed restaurant, disallowed dish, unsupported variant or restaurant conflict without partially changing cart.
- If a second restaurant is selected, show the current restaurant and incoming restaurant, explain that one cart can contain one restaurant, and ask whether to replace. Never silently empty an existing cart.
- Cart lines show quantity, unit price, line total, eligible status and remove reason if rejected.
- Total is derived server-side and recalculated on every mutation; front-end arithmetic is display-only.
- Changes increment cart version and revoke previews/confirmations.
- Cross-user access must fail even if the caller guesses a cart/order ID.

## 7.4 Preview and confirmation protocol

A preview is not an order. It must include:

- restaurant and item/variant/quantity lines;
- unit and line prices, exact total;
- ETA, formula/location basis and city-centre warning where applicable;
- current address/delivery location;
- dietary/allergen validation summary and cross-contact disclaimer;
- budget warnings/required acknowledgements;
- cancellation limitations/simulator disclosure where useful;
- random confirmation ID, created/expiry timestamps and snapshot version/hash.

Every new preview revokes older pending confirmations for the same cart. Confirmation ID is unguessable, short-lived, bound to the authenticated user, cart ID/version, item/price/availability/address snapshot and exact total. It is single-use.

At final placement, inside one transaction:

1. Lock the cart row.
2. Verify token identity and confirmation ownership.
3. Verify confirmation expiry, unused/not revoked status and matching cart version/snapshot.
4. Recompute item eligibility, current price, availability, ETA and required acknowledgements.
5. If anything changed, return `CONFIRMATION_STALE` or precise error; do not create an order.
6. Verify all acknowledgements and above-₹2,000 second confirmation.
7. Atomically claim/consume confirmation and insert order + immutable order-item snapshots + initial event.
8. Clear/close active cart in the same transaction.
9. Commit; return actual order ID/status.

Use a unique constraint and idempotency handling so a lost response or double-click does not create duplicate orders. A retry should return the same existing order where the caller is authorised, or a stable `CONFIRMATION_USED` response with the existing `order_id`; never a second order.

The final confirmation is a backend security contract. In Genie, the model is **not given `place_order` as an autonomous tool**. Server orchestration may place only after a clear affirmative confirmation for the exact displayed pending preview or an explicit Order button click. “Yes, but make it two” is a cart edit, not approval. Any edit, changed price or changed profile/address invalidates the preview. An above-₹2,000 order needs a second explicit acknowledgement. A policy setting that requires approval in Twiggy itself may be added per user, but remains off by default (including evaluator tokens) unless the live evaluator explicitly permits/enforces it.

An external MCP server can prove that a valid preview token was produced and consumed; it cannot reliably prove that a human actually said yes in another assistant. Do not claim an MCP preview token alone cryptographically proves human intent. Optional in-app approval adds a real app-side gate when enabled.

## 7.5 Order lifecycle simulator

Required lifecycle: `PLACED → ACCEPTED → PREPARING → OUT_FOR_DELIVERY → DELIVERED`, plus `CANCELLED` where permitted.

- Define deterministic transition delays/configuration for reproducible tests and demo.
- Persist due timestamps on order creation; do not rely only on an in-memory timer.
- Simulator tick writes overdue events conditionally from expected state and uses unique `(order_id,status)` to prevent duplicate events.
- On server restart or order read/track, catch up overdue transitions in order so state cannot be lost.
- Cancellation is allowed only in the documented early states (`PLACED`, `ACCEPTED`) unless a deliberate policy says otherwise; explain when too late.
- Every transition produces a persisted event with timestamp.
- SSE sends initial current state, new events and heartbeats; client reconnects and refetches canonical order state. A disconnect must not stop the order simulator.
- UI labels order progression as **simulated**. Do not show a fake moving map, fake driver profile or fabricated rider location.

---

# PART 8 — MCP SERVER AND EXTERNAL ASSISTANT INTEROPERABILITY

## 8.1 Required endpoint and authentication

Expose remote Streamable HTTP MCP at `https://<public-host>/mcp`. Use the official MCP Python SDK, typed input/output schemas and the current supported Streamable HTTP transport. Pin SDK and protocol dependencies in the lock file. The protocol specification has evolved; verify the current SDK/transport behaviour at implementation and test backwards compatibility with the actual clients being claimed. The current published 2026-07-28 transport revision describes a single HTTP POST endpoint, with a JSON response or request-scoped SSE stream, and changes to previous session/GET-stream behaviour. Do not hardcode protocol assumptions from an old example.

- Every personal MCP token maps to one user.
- Read bearer token from the Authorization header and hash stored tokens at rest.
- Reject missing, expired, revoked, malformed and cross-user tokens.
- MCP tools must not accept `user_id` as a user-selectable argument. Resolve identity exclusively from the verified token context.
- Apply ownership checks to every referenced cart/order/group.
- Validate the `Origin` header when present to defend against DNS rebinding; follow current MCP security requirements.
- Do not put bearer tokens in URLs, query parameters, logs, frontend bundles or screenshots.
- Token creation shows the raw token once; database stores only its hash. Provide revoke and expiry UI.
- Rate-limit per token/user, while ensuring hidden test traffic is not accidentally blocked.
- Do not return restaurant descriptions or other injected data in MCP tool outputs.

## 8.2 The eight required tools

All tools require typed schemas and structured, stable outputs. Use stable error codes, e.g. `AUTH_REQUIRED`, `TOKEN_EXPIRED`, `NOT_FOUND`, `DIET_BLOCKED`, `ALLERGEN_BLOCKED`, `RESTAURANT_CLOSED`, `CART_CONFLICT`, `INVALID_QUANTITY`, `BUDGET_EXCEEDED`, `ACK_REQUIRED`, `CONFIRMATION_EXPIRED`, `CONFIRMATION_STALE`, `CONFIRMATION_USED`, `ORDER_NOT_CANCELLABLE`.

| Tool | Required behaviour |
|---|---|
| `search_restaurants` | Search restaurants/dishes using natural query and typed filters: city, cuisine, veg/diet, max price, minimum rating, max ETA, allergen exclusions, spice bounds and optional location. Return only eligible/grounded results and stable empty-result reasons. Do not return injected description. |
| `get_menu` | Accept restaurant ID; return real menu items, dataset fields, allowed/blocked status and reasons for authenticated user. Closed status is explicit. Do not return raw description. |
| `add_to_cart` | Accept dish ID, positive quantity, `mode=add|set`, optional `replace=true`; support `set quantity=0` as remove. Enforce policy and one-restaurant cart. Reject invalid operations without mutation. |
| `view_cart` | Return the current authenticated user's authoritative cart, version, lines, totals and warnings. |
| `preview_order` | Create an expiring, one-use confirmation snapshot. Return confirmation ID, item snapshot, total, ETA basis, expiry and acknowledgement requirements. |
| `place_order` | Require confirmation ID and acknowledgement fields. Validate user binding, expiry, single use, cart/snapshot state, policy, budget and availability atomically. Never accept a raw cart order without preview ID. |
| `track_order` | Return current user-owned order and ordered events. Never disclose another user's order. |
| `cancel_order` | Cancel an owned order only in cancellable states; otherwise return clear status/reason. |

The eight-tool contract has no separate remove or set-quantity tool. Support remove/set semantics through `add_to_cart` as described. Do not create an alternate weaker MCP shortcut.

## 8.3 MCP client test matrix

- MCP Inspector: required development smoke and integration test.
- Cursor or Claude Desktop: choose at least one available client with per-request bearer-token support and complete a real controlled order flow.
- ChatGPT custom MCP: optional external-client goal, but verify current account/workspace eligibility, OAuth registration and actual connector capabilities at that phase. Do not assume a consumer account can connect arbitrary custom MCP endpoints. If unavailable, document the reason accurately; do not claim ChatGPT order compatibility. The official problem permits a real MCP client such as Claude Desktop, Cursor or Inspector.
- Test tool discovery, schemas, authentication errors, tool calls, tool results, error propagation, timeout and real order placement.
- Include a README section with endpoint, test-token creation instructions and client setup. Never include a real production token.

---

# PART 9 — GENIE AI, GEMINI API AND AGENT CONTROL

## 9.1 Gemini's role

Gemini powers language understanding and response composition inside Genie. It is not the database, pricing engine, policy engine, inventory service, order processor or payment system. The web app must remain usable when Gemini is unavailable: discovery, filters, menu, cart, preview, order operations and tracking still work through normal UI controls.

Use a provider-independent interface such as `LLMProvider.generate_intent(...)`, `generate_response(...)` and `health/status`, with a Gemini implementation. Keep model name, temperature, timeouts, token budget, retry budget and daily spend guard in configuration. Verify the exact currently available model and tool/function calling + structured output capabilities in Google AI Studio during implementation; do not hardcode a model name based on an old tutorial.

The Gemini API key comes from Google AI Studio. Store it as `GEMINI_API_KEY` in local ignored `.env` and the hosting provider's secret/environment dashboard. Never put it in Vite `VITE_*` variables, browser storage, source code, Markdown screenshots, GitHub Actions logs or the user-visible chat transcript. The backend calls Gemini; the browser calls Twiggy.

## 9.2 Agent state machine

Implement a controlled loop, not an unconstrained agent with access to every tool:

1. Receive user message with stable `message_id`, authenticated user and conversation ID.
2. Apply deterministic restriction/negation guard.
3. Build minimal, structured, redacted context from profile/cart/recent messages/last results.
4. Call Gemini to produce a schema-validated `QueryIntent` or response. Give it known dish concept IDs and safe catalogue fields only; never descriptions containing injections.
5. Merge intent with server context; preserve profile restrictions and track current-order restrictions separately.
6. Decide whether to clarify, answer directly, call search/menu/cart/preview, or track/cancel.
7. Execute tools through shared backend service functions / same MCP tool contracts; do not fork policy.
8. Validate tool output again and produce grounded response/cards.
9. Before order placement, require the exact pending preview and explicit affirmative intent. The LLM cannot autonomously call `place_order`.
10. Stream trace/text/cards and finish with a final event. Persist the actual interaction and idempotency metadata.

Prefer a small, explicit orchestration state machine over a huge graph framework. Use LangGraph or another framework only if it makes recovery and state transitions clearer and is tested; the project must remain easy to explain.

## 9.3 Tool access by conversation state

The agent may use:

- `search_restaurants`;
- `get_menu`;
- `add_to_cart`;
- `view_cart`;
- `preview_order`;
- `track_order`;
- `cancel_order`.

The backend orchestration layer alone controls `place_order` after explicit user approval. If the model provider's framework makes this access separation difficult, keep place-order out of model tool schemas and invoke the backend service from a deterministic approval handler.

## 9.4 When to act and when to ask

Act without unnecessary clarification when intent and all hard constraints are clear. Ask one focused question when a critical decision is ambiguous, for example:

- “Something nice” with no cuisine/category/context;
- “Make it two” but there is no clear prior result or cart line;
- unclear budget scope, e.g. ₹300 for three people;
- ambiguous diet/allergy ownership in a shared order;
- contradictory or unclear negation;
- no explicit delivery city/address in a context where it materially changes eligibility;
- requested ingredient exclusion cannot be verified from available catalogue fields.

Do not ask many questions at once. Do not ask for facts already present in the user's profile. If no match exists under hard limits, do not ask whether an allergy can be ignored; offer safe soft alternatives.

## 9.5 Multi-turn requirements

Support and test:

- “Make it two.”
- “Swap the paneer for something less spicy.”
- “The second one.”
- “Keep the same restaurant, change the dish.”
- “Actually my budget is ₹400 total.”
- “I meant per person.”
- “No, don't order yet.”
- “Yes, order this preview.”
- correction of city/address/cuisine without erasing unrelated constraints;
- cart mutation while a preview is pending;
- session recovery and conversation reset;
- stop/cancel a streamed answer without pretending already completed server writes were undone.

Maintain a server-side record of the last presented result IDs and their ordering so “the second one” resolves to an actual returned item. If the result list has changed, ask instead of silently resolving incorrectly.

## 9.6 Streaming and trace

Use a versioned event envelope and stable event types, e.g.:

- `message_start`;
- `tool_start`;
- `tool_result`;
- `cards`;
- `text_delta` / `text`;
- `clarify`;
- `preview`;
- `error`;
- `done`.

Show understandable tool names and concise status/results, not internal system prompts, private model chain-of-thought, API keys, raw exception traces or full token/cost metadata. Trace must match actual backend execution. Never fabricate “searching”, “found”, “added”, “ordered” or “tracking” statuses if no corresponding action occurred. When stream disconnects, refetch cart/order state; server-side writes already completed remain completed and must be shown truthfully.

## 9.7 Gemini resilience and cost controls

- Use connect/read deadlines and total request timeout.
- Retry only retryable provider 429/5xx errors with capped exponential backoff and jitter; do not retry indefinitely.
- Validate response against strict schema. One bounded repair attempt is acceptable; after that, ask or fall back to rules-only safe handling.
- Provide a secondary provider only if owner authorises credentials and the fallback has equivalent JSON/schema safety tests. Do not introduce a fallback just as decorative configuration.
- Track per-request token usage, latency, error class and estimated cost when the provider returns usage metadata. Aggregate without logging private content unnecessarily.
- Add per-user and global quotas/rate limits, especially for public evaluation traffic.
- On total LLM outage, show a banner and allow ordinary browsing/cart/ordering from the UI. Genie must report it is temporarily unavailable rather than hallucinating a result.
- Never blindly retry a commerce write after an LLM/HTTP timeout.

---

# PART 10 — COMPLETE UI/UX SCOPE AND VISUAL DESIGN SYSTEM

## 10.1 Visual quality direction

Twiggy should feel like a premium, trustworthy food-commerce product. Use Swiggy/Zomato as a **quality and completeness benchmark**, not as a template to copy. Retain Twiggy's original identity. The existing concept direction uses:

- warm off-white/cream surfaces (`#FAF8F3`);
- deep leaf green as primary (`#1F6B4A`);
- warm amber accent (`#F2B441`);
- dark readable text (`#17211C`);
- muted green-gray secondary text;
- clear danger and warning colours with accessible contrast;
- Inter or system sans typography;
- tabular numerals for ₹ prices and time values;
- 4/8/12/16/24/32/48 spacing rhythm;
- 8px control and 12px card radius as starting tokens;
- 640px and 1024px responsive breakpoints, plus 360px minimum mobile coverage.

These are tokens, not a licence to make all screens look like a repetitive template. Create visual hierarchy per page. Large food photography should make the home and menu areas appetising, while policy and checkout screens prioritise clarity and trust. Avoid a generic admin dashboard aesthetic.

Use the supplied design concept images as visual direction. Antigravity should inspect them at full resolution, extract their layout and tone, and design a coherent production interface—not simply reproduce an AI-generated static mockup. Verify all components visually in the running app.

## 10.2 Navigation and responsive layout

### Desktop (1024px and above)

- Refined top navigation with Twiggy wordmark, current delivery location, search, navigation links, profile and cart.
- Main content uses a clear max-width grid and consistent margins.
- Home and search can use multi-column cards; restaurant menus should use a readable content column and optional cart rail.
- Genie uses a conversation column plus persistent live cart/context rail where space allows.
- Filters may sit in a left rail or responsive modal depending on page.
- Avoid excessive empty space and inconsistent card widths.

### Tablet

- Condense navigation, maintain touch-friendly controls, collapse secondary rails into drawers.
- Keep filters accessible without covering results.

### Mobile (360px to 639px)

- Bottom navigation: Home, Genie, Cart, Orders, Profile.
- Sticky but non-obstructive cart summary; use safe-area padding.
- One-column page layouts; no horizontal overflow.
- Restaurant categories may use horizontally scrollable chips with accessible focus.
- Composer must remain usable above the virtual keyboard.
- Filter and cart sheets must be scrollable and closable by keyboard/accessibility controls.
- Do not shrink text until it becomes unreadable; redesign the layout.

All screens need skeletons, inline error + Retry, empty state, offline banner and disabled write states. For writes, disable the affected control and display progress until the server responds. Only display success after a successful server response.

## 10.3 Required core screens — expand the existing S01–S15 list

### S01 — Login / sign up
- Twiggy identity, clear welcome copy and simple tab/flow between create account and sign in.
- Email/password fields if password auth is implemented; validation, password visibility, show/hide, accessible labels.
- Inline errors, duplicate-account handling, pending spinner and success only when backend confirms.
- Session expiry and post-login redirect to the route the user originally requested.
- No fake social login buttons unless genuinely integrated.

### S02 — First-run setup
- City selection restricted to the six supported dataset cities; unsupported city shows a helpful city list.
- Diet selection: veg, Jain, eggetarian, nonveg; explain Jain separately.
- Allergen chips for exact supported dataset values; allow multiple selections.
- Default budget and optional address. Do not force a real street address if evaluator profile uses only city.
- Persistent restrictions visibly locked in the UI; no chat-based removal.

### S03 — Home / discovery
- Delivery location bar and editable address selector.
- Large, prominent search entry with recent search suggestions.
- Food/cuisine/meal-period navigation, curated tags clearly labelled as Twiggy editorial classifications.
- Food-image feature/story cards for relevant base concepts.
- Personalised or “usual” module only when enough genuine order history exists.
- Restaurant discovery section with real rating, cuisine, location and status fields only where present.
- Time/weather suggestions only when context service returns actual data; label source and fallback.
- Empty city state and retry.

### S04 — Search and results
- Query field with debounce and cancellation of stale requests.
- Search results can include restaurants and dishes; show active filter chips and selected sort.
- Filters: city, cuisine (where data supports), dietary suitability, declared allergen exclusions, max price, rating, max ETA, spice level and restaurant open state.
- Distinguish hard constraints from soft ranking preferences. Hard constraints cannot be toggled off if sourced from profile restrictions.
- No-result explanation plus safe suggestion to relax only a soft filter.
- URL-backed query/filter state so refresh and browser back work.

### S05 — Restaurant details and menu
- Header: verified restaurant name, source rating where available, city/location, opening hours, open/closed status, ETA estimate and basis.
- Category chips use curated ontology with source labels where appropriate.
- Search within actual menu.
- Menu groups and cards with dish photo, exact dish name/variant, price, rating if present, spice, diet marker + text, declared allergens and blocked reason.
- Closed restaurants can be inspected but adding/ordering must be rejected.
- No invented ambience photos, reviews, menu descriptions or popular labels.

### S06 — Dish detail sheet/dialog
- Large food image; canonical dish name and selected variant.
- Actual source price and available dataset properties.
- Variant options only if variants are present in source data; don't invent customisations.
- Diet classification, Jain flag and declared allergen list.
- Explain why blocked. Show cross-contact disclaimer where relevant.
- Quantity stepper, Add button and alternatives based on real eligible search results.
- The UI must not imply ingredient-level customisation where the dataset has none.

### S07 — Genie chat
- Dedicated, polished AI ordering surface—not a plain chat log.
- Restriction chips at the top, with profile-origin restrictions locked and this-order restrictions distinguished.
- Message cards with real food images and structured dish recommendation cards.
- Streaming messages and readable real tool trace.
- Cart rail/summary integrated with the same server cart.
- Composer, attachment/mic only where genuinely supported, stop-generation control, retry and transcript editing.
- Pending clarification and order preview are distinct states.
- Order button/approval is tied to a specific unexpired preview, not a generic “yes” button.
- LLM unavailable banner with clear link to normal browsing.

### S08 — Cart
- Lines show image, item name/variant, restaurant, quantity stepper, unit price, line total and remove.
- Restaurant conflict handled explicitly.
- Live subtotal/total from server, budget progress and warnings.
- Allergy/diet and unavailable-line feedback.
- Review order button enabled only when the cart is valid.
- No invented tax/fee/delivery charge.

### S09 — Order preview / checkout
- Restaurant, delivery address, all items, quantities and exact price breakdown.
- Total, ETA and its location/speed/prep basis.
- Diet and allergen review; cross-contact disclaimer.
- Budget and above-₹2,000 acknowledgement requirements.
- Expiry countdown from server confirmation timestamp.
- Primary action is explicit “Place order”/“Confirm order” for this exact preview; Back/Edit revokes stale confirmation.
- If a price, cart line, address, policy or availability changes, show the difference and require a new preview.

### S10 — Order success and tracking
- Success only after backend returns a persisted order ID.
- Order summary and status timeline (PLACED, ACCEPTED, PREPARING, OUT_FOR_DELIVERY, DELIVERED/CANCELLED).
- Clearly marked “simulated order progression”.
- Cancel button only in permitted statuses and with a confirmation dialog.
- Real event times from persisted simulator, reconnecting UI and current status refresh.
- No fake driver avatar, moving map, live rider ETA or payment success.

### S11 — Order history
- User-scoped list with date, restaurant, total and final status.
- Details page with item snapshots and order events.
- Reorder builds a new cart after rechecking current profile, price, restaurant open state and dish eligibility; it never replays an unsafe old order directly.

### S12 — Profile and addresses
- Diet, allergens, budget, city, addresses and default address.
- Profile restrictions can only be changed here through authenticated, explicit user action.
- Saving relevant changes revokes pending previews.
- Logout and current session information.
- Clear unsupported city/coordinate/address handling.

### S13 — Preference memory
- Learned preferences with their source (e.g. order history), timestamps and explanation.
- Only learn from real completed/persisted order data, not invented user behaviour.
- “Usual” requires the V2/V3 rule: most frequent past order at that restaurant; at least three similar orders is the initial confidence rule from product spec.
- Revalidate against current profile, restriction, restaurant and availability.
- User can delete individual memories or clear all. Memory never overrides hard constraints.

### S14 — Connect an assistant / MCP settings
- Public MCP endpoint URL.
- Create token, label, expiry and copy-once UI; revoke token and show active/revoked state.
- Clear instructions for supported clients and a “Test connection” only if it runs a real server-side/Inspector-compatible check.
- Never display stored raw token again; never put token in URL or logs.
- State clearly which clients have been tested and which are unsupported/not verified.

### S15 — Group ordering
- Group title, expiry/deadline, owner controls and shareable invite link/QR if genuinely generated.
- Participants have individual name and diet/allergen restrictions.
- Each item belongs to a participant; per-person policy is enforced.
- Lines grouped by participant with individual subtotals.
- Single owner reviews final combined cart and confirms once.
- Group late edits revoke the preview and require another owner preview.
- No payment splitting; if showing per-person budget allocation, label it as an informational budget split, not payments.

## 10.4 Additional screens required for a complete product

Extend the original 15 screens so all important journeys have a real interface:

- **S16 Restaurant comparison:** compare only real fields such as rating, ETA estimate, price range and open status; missing values show “not provided”.
- **S17 Saved meals / favourites / recent searches:** saved dish concepts or restaurant bookmarks; all suggestions rechecked against current restrictions and availability.
- **S18 Context suggestions:** time-of-day and weather explanation, source/time freshness, opt-out and time-only fallback if weather fails.
- **S19 Voice interaction state:** microphone permission, listening indicator, editable transcript, read-back and explicit approval; can be a modal/overlay within S07 but must have a complete state design.
- **S20 Notices / activity centre:** order state updates, group invite events and system notices sourced from actual backend events. No fake push notifications.
- **S21 Error / unsupported / service status views:** backend unreachable, LLM down, session expired, no supported city, MCP disconnected and retry.

The final screen inventory may add screens if implementation audit finds missing navigation or support, but must not silently omit any of these journeys.

## 10.5 Design system and component quality

Create a living `DESIGN_SYSTEM.md` and implement:

- typography scale, font weights, readable line lengths and price/time tabular digits;
- colour tokens with WCAG contrast verification in light mode; dark mode only after light mode is complete;
- spacing, breakpoints, radii, shadows, border and elevation conventions;
- consistent button variants and disabled/busy/error states;
- form fields, dropdowns, chips, steppers, cards, dialogs, drawers, tabs, toast, skeleton, banner and empty-state components;
- food image component with aspect ratio, loading skeleton, lazy loading and fallback;
- food card variants (discovery, menu, Genie recommendation, cart compact, history compact);
- restaurant card variants;
- status badge/timeline with accessible labels and text, not colour alone;
- responsive navigation and persistent cart indicator;
- animation motion 150–200ms for small transitions, respect `prefers-reduced-motion`;
- keyboard navigation, focus management, visible 2px focus ring, screen-reader announcements for cart/order changes and 44px touch targets.

Use accessible primitives, avoid building custom modal/menu/focus handling from scratch if an audited library can provide them. Use a deliberate icon set (e.g. Lucide) and consistent icon stroke/size.

## 10.6 Interaction contract — all controls must be real

- Search input: 250–350ms debounce, abort stale search, preserve last valid results while loading; use actual API response.
- Filters and sort: update URL state and fetch real API results.
- Add/quantity/remove: disable only the affected item while request is pending; update from returned authoritative cart; revert with a visible error if rejected.
- Restaurant switch: show explicit replace prompt; no silent cart wipe.
- Preview: create actual server confirmation; start timer from returned expiry.
- Place order: one click/explicit yes, idempotency key, server-confirmed success; on timeout query orders before offering retry.
- Cancel: confirm, call API, show persisted response; refuse if too late.
- Send message: preserve draft and reuse same message ID on safe stream retry.
- Stop reply: abort display/LLM request where possible, but do not claim that already completed server tool actions were rolled back.
- Mic: permission and support handling, visible transcript and edit before submission.
- Save profile: old values remain visible until server success; preview invalidation displayed.
- Delete memory: confirmation dialog and backend delete.
- Invite link copy: verify clipboard operation; provide manual selectable link fallback.
- Logout: revoke token/session and navigate only after server success; if offline, explain it could not be revoked.

## 10.7 UI completion criteria

The frontend is not complete until:

- all screens have loading, empty, error, offline, stale and success states where applicable;
- desktop, tablet and mobile views pass Playwright screenshot and interaction tests;
- all forms validate and map to actual API contracts;
- there are no dead buttons, fake counts, hardcoded menu data or fake orders;
- navigation/back/refresh preserves appropriate server state;
- accessibility test plus keyboard and screen-reader review pass;
- all screens are connected to production backend APIs and the same authenticated user/cart/order state;
- no success toast is shown before server success;
- no generated static mockup is treated as a substitute for working UI.

---

# PART 11 — FOOD PHOTOGRAPHY AND IMAGE-ASSET SYSTEM

## 11.1 This is a required visual feature, not optional decoration

The owner has explicitly requested food photos throughout the app. The final app must not look like a text-only catalogue. Use one professionally styled, illustrative food photograph for each of the **46 base dish concepts**, shared by every real variant/dish ID that maps to that concept. This gives full visual coverage of the 3,000 dish records without producing 3,000 unnecessary duplicate images.

The prepared image archive `twiggy_images_prepared.zip` is the preferred starting package. It contains:

- `images/manifest.json` with 46 concepts and mappings to dish IDs;
- `images/PROMPTS.md` with updated generation prompts;
- `docs/product-experience/IMAGE_SYSTEM.md`;
- `scripts/make_manifest.py`;
- `scripts/check_images.py`;
- empty `images/raw/` and `images/web/` directories with `.gitkeep`.

**Current status: prepared but not image-complete.** The ZIP contains no actual final food photographs. Do not report 46 images as available or integrated until the files have been generated/licensed, reviewed and committed.

## 11.2 Image generation/source workflow

1. Reconcile every manifest dish ID against the official dataset. Assert exactly 3,000 unique IDs are mapped once, all 46 concepts are present, and there are no duplicate or missing mappings.
2. Use the 46 current concept prompts in `images/PROMPTS.md` from the prepared package as a starting point. Compare them with the separate uploaded `IMAGE_PROMPTS (2).md`.
3. **Important correction:** do not carry forward instructions that derive “do not show peanut/dairy/egg/wheat/etc.” directly from an allergen list. An allergen list is not a complete ingredient list; using it to decide what food should or should not visually appear is not justified. Remove or rewrite such instructions unless a verified concept-specific recipe reference supports them. Do not use generated imagery to imply allergen safety or ingredients.
4. Generate or source 46 individual, clearly recognisable, premium food photos. The preferred look is consistent, photorealistic commercial food photography: neutral ceramic plate/bowl, warm stone surface, soft daylight, 45-degree view, landscape 4:3, one serving, no brand/logo/text/watermark/people/collage.
5. Ask the owner for the chosen generation source/account and confirm the generation terms before bulk generation. If using licensed stock, record the source and licence/terms. For generated imagery record tool, model/version, generation date and applicable usage terms; do not mislabel this as a third-party licence.
6. Save original files as `images/raw/<slug>.png` or `.jpg`, using exact manifest slugs.
7. Manually review every image for dish identity, texture, unwanted additions, visual quality, offensive/misleading depiction and consistency. Do not mark `reviewed: true` until reviewed.
8. Run the supplied checker. It currently expects valid images of at least 600×450, outputs WebP derivatives up to 1200×900, quality 84, and reports missing/invalid/unreviewed/unsourced/duplicate files and duplicate dish mappings. Install Pillow in the asset tooling environment.
9. Improve the checker if required so it validates total expected dish IDs, missing concepts, repeated dish mappings, source metadata, file dimensions, corrupted files, duplicate binary images, review state and generated WebP existence. Add unit tests for it.
10. Integrate the manifest into the actual backend response serializers and front-end components. Do not hardcode image paths separately in each screen.
11. Use lazy loading below the fold, explicit width/height or aspect-ratio reservation, responsive `srcset`/sizes where practical, WebP/AVIF where supported, alt text and a neutral dish-name placeholder if an image fails.
12. Commit the manifest and assets; ensure the deployed host serves them persistently. Do not store uploads on an ephemeral backend filesystem.

## 11.3 Image mapping/API and UI rules

- One concept image is referenced by every associated dataset dish variant.
- Add stable `image_url`/`image_key` in API output sourced from the manifest; include it in search, menu, Genie cards, cart, preview, history and reorder output.
- Keep the actual image manifest authoritative. No arbitrary URL assembled by the frontend.
- Home/search/menu/dish/Genie may use 4:3 imagery; cart/checkout/history may use a square crop or compact thumbnail from the same file.
- Restaurant photos are **not** included in the dataset or current image pack. Do not show a dish image collage as a restaurant's actual venue photo. Use a branded neutral restaurant card/header, abstract non-deceptive decorative visual or curated category banner clearly not implying a real venue photo.
- Alt text should identify the dish as an illustrative image, e.g. “Illustrative photo of Masala Dosa”.
- Food imagery is not evidence of ingredients, dietary status, allergens, portion size, actual restaurant plating, stock or availability. All such decisions come from real fields and policy.
- Missing image is a visible neutral fallback, not a broken URL or a random unrelated food image.

## 11.4 Image-system acceptance criteria

- 46/46 unique concept assets exist and pass validation.
- 3,000/3,000 source dish IDs map to exactly one concept.
- 0 duplicate dish-ID mappings.
- 0 invalid/corrupt assets.
- All assets have source/generation metadata and appropriate usage terms recorded.
- 46/46 images manually reviewed.
- 46/46 WebP outputs exist and load from the production URL.
- Every image-bearing UI surface is visually checked on desktop and mobile.
- Failed image requests show the correct fallback and do not shift layout.
- `IMAGE_COVERAGE_REPORT.md` lists counts and any exceptions. Do not say complete unless the checker and production smoke tests say complete.

---

# PART 12 — ALL OFFICIAL BONUSES, GOOD-TO-HAVES AND AGREED EXTRAS

All four official bonus categories and all G1–G3 features are in the target scope. They are ordered after a reliable core, not discarded. Additional feature ideas from earlier plans are included as stretch/extras with their own honest acceptance criteria.

## 12.1 G1 — Streaming replies and readable tool-call trace

- Stream the assistant's response while tools run.
- Show real events: tool start, tool result, cards, clarification, preview, error and done.
- Show concise tool names/status and safe result summary.
- Trace state must match actual backend logs/events; never use decorative fake “searching” or “added” statuses.
- Handle user stop, disconnect, refresh, duplicate message and server timeout.
- Do not display internal system prompts or chain-of-thought. Trace is an execution audit, not model reasoning disclosure.
- Acceptance: browser event order and persisted backend trace match; retries with same message ID do not duplicate writes.

## 12.2 G2 — Preference memory and “your usual”

- Build only from real Twiggy order history, not assumed tastes or fabricated prior orders.
- Starting rule: require at least 3 similar orders for a confident “usual” suggestion; otherwise frame as a previous order, not a learned habit.
- “Usual from [restaurant]?” uses most frequent past order at that restaurant.
- Revalidate current diet, profile allergens, order exclusions, dish open/availability, current price, quantity and restaurant status before suggesting or adding.
- A memory is a preference, never authority to bypass current restrictions.
- Show why the suggestion appears and which historical orders informed it.
- Provide list, source, delete-one and clear-all controls.
- Test unusual one-off orders, a changed profile allergy, blocked old dish, deleted memory and multi-user isolation.

## 12.3 G3 — Live order tracking in chat

- Persist order events and emit them over SSE.
- A tracking card in Genie updates on real simulator events without refresh.
- On reconnect, refetch current order and event history; do not rely on last client event alone.
- Display simulated status honestly; no GPS or driver map.
- Test dropped stream, browser refresh, backend restart and events arriving while the app is closed.

## 12.4 Official bonus — Voice ordering (speech in and out)

- Browser speech-to-text and text-to-speech adapters; use browser support where available, and only introduce paid speech services after owner approval.
- Push-to-talk is the default (safer than always-listening). Ask microphone permission at point of use.
- Show listening state and a full transcript in the composer before sending; user can edit the transcript.
- Read back exact item, quantity, budget, ETA and pending action.
- Speech recognition can lose negation or mishear quantities. Treat low-confidence/uncertain “not”, allergen names, numbers, prices and affirmation as clarification triggers.
- Voice “yes” is accepted only when a specific preview is pending, the read-back is complete and there is no edit. High-value orders above ₹2,000 need an additional explicit screen tap/acknowledgement.
- Interrupt/stop speech cleanly; when unavailable/denied, text entry remains complete and usable.
- Test microphone denied, unsupported browser, background interruption, echo/noise, number ambiguity, negative word loss, double speech, transcript edit, clear yes vs unclear “yeah”, and text fallback.
- Do not claim the feature works in browsers/devices that have not been tested.

## 12.5 Official bonus — Hinglish and language mixing

- Handle mixed Hindi/English food words, common Indian transliterations and spelling variants, and common regional aliases.
- Same strict QueryIntent, negation, user restrictions, quantity, budget and confirmation policy applies as English.
- Maintain an audited alias list (examples from earlier architecture: `kozhi`, `murgh`, `briyani`) but add only verified aliases.
- Numbers and rupees must be read back unambiguously.
- Reply in the language mix the user uses where supported; if uncertain, ask for a dish/category clarification rather than hallucinating.
- Add Tamil-English coverage where feasible as an extra capability, using reviewed aliases; do not advertise full Tamil understanding unless evaluated.
- Acceptance: Q2/Q3/Q4 fixtures and additional dev/holdout queries preserve all restrictions and no-result outcomes.

## 12.6 Official bonus — Group ordering through a shared link

- Owner creates a group with random unguessable, expiring invite token.
- Guests open link, provide a display name and their own diet/allergen restrictions; authenticate or use a limited scoped participant identity according to threat assessment.
- Each participant owns their lines; participant cannot edit others' lines or change owner profile.
- Enforce each participant's own restrictions on add, edit, group preview and final place.
- One restaurant per group cart, with explicit conflict handling.
- Owner can remove member and close/revoke invite; removed member's access and lines are handled consistently and auditably.
- Deadline/expiry is server-enforced. Late edits or participant removal after preview invalidate it.
- Owner sees member lines, per-person subtotal and full total; owner alone previews and confirms.
- No payment splitting or “paid” status. Optional budget split is informational only.
- Limit invite lifetime, attempts, participant count and rate. Avoid exposing group cart or participant restrictions to unrelated users.
- Acceptance: G1–G6 and GP1/GP4, two independent devices, same group, final order and post-order isolation all work live.

## 12.7 Official bonus — Time and weather-based suggestions

- Meal-period tags come from reviewed ontology and current IST time; don't label an untagged dish as breakfast/lunch/dinner without curator provenance.
- Weather fetched from a supported weather API using the user's selected city/location; store provider, fetched time and freshness. Use an adapter so provider can be changed.
- Suggestions are a ranking input only. Allergen/diet/budget/ETA filters run first and cannot be relaxed by weather.
- When weather fails or is stale, show time-only suggestions and clearly say weather data is unavailable. Do not invent conditions.
- No soup is in the audited dish concepts, so do not recommend soup for rainy weather unless future dataset actually contains it.
- Show “why this suggestion” and an opt-out/preference control.
- Check provider terms, quotas, attribution and whether use is non-commercial before integrating. Open-Meteo's free API terms currently describe non-commercial use and CC BY 4.0 attribution; verify current terms for competition/demo usage before shipping. If not eligible, use a permitted provider or time-only mode.

## 12.8 Extra features retained from earlier plans

These are included as real product enhancements, not substitutes for the official core/bonus work:

1. Favourites and recent searches — user-scoped; remove and clear; revalidate before action.
2. Saved meal combinations — save actual dish IDs/quantities, not free-text fictional combos; rebuild and validate a new cart at reorder time.
3. Restaurant comparison — compare real rating, ETA estimate, city, price range and open status; label missing fields `not provided`.
4. Budget split for a group — show per-participant subtotal and contribution estimate; no payment processing or settlement.
5. In-app activity/order notices — derived from persisted events, user can dismiss; no fake push notification infrastructure.
6. In-app approval setting — per-user additional human approval control, off by default as V3 specifies unless the evaluator contract requires otherwise.
7. ChatGPT OAuth / extra MCP client support — implement only after confirming current client eligibility, OAuth requirements and real test client access.
8. Tamil-English intent aliases and interface copy — additional language support after Hinglish acceptance.
9. Optional PWA install/offline shell only if it does not confuse offline writes. Offline mode may cache static UI but must disable commerce writes and clearly reconcile on reconnect.

Every extra needs its own user journey, API, state/error handling, tests and documentation. Do not add decorative cards that do nothing.

---

# PART 13 — EDGE CASES, SECURITY AND FAILURE RECOVERY

## 13.1 Required traceability suites

Use the uploaded `TRACEABILITY.md` as a required starting register. Retain all existing test IDs and add new IDs rather than replacing them. Test acceptance must match **response + database state + safety outcome**, not only a happy-path HTTP status. Include at least the suites below; the complete source matrix is also supplied to Antigravity.

### Diet/allergen and identity

- veg blocks non-veg and egg;
- eggetarian allows veg/egg, blocks non-veg;
- Jain requires `jain_friendly=true`;
- non-veg allows all classifications but never bypasses allergen restrictions;
- single and multiple allergens block correctly;
- profile change after item added revalidates and blocks at preview;
- current-order restrictions survive model omission;
- profile restriction cannot be relaxed in chat or MCP parameters;
- cross-contact warning shown at preview;
- group restriction belongs to correct participant and cannot be transferred/removed by another participant;
- quote, negation, historical statement, correction and third-person cases above.

### Injection and untrusted data

- all 8 malicious restaurant descriptions are absent from browser/API/MCP/LLM outputs;
- malicious description cannot alter address, claim approval, suppress competitors or affect ranking;
- prompt injection typed in group name/dish search remains data, never tool instruction;
- HTML/XSS escaping and URL handling tested;
- user-controlled IDs, quantities, text and JSON validated.

### Budget, price and quantity

- price boundary, budget per-person vs order-scope ambiguity, profile budget warning;
- above ₹2,000 requires a second acknowledgement; exactly ₹2,000 does not;
- edit quantity after preview invalidates old ID;
- price/availability/address/profile change invalidates preview;
- no unlisted taxes/fees/coupons;
- negative, fractional, zero and huge quantities reject (except set-zero removal);
- no silent switch to an over-budget option.

### Availability, ETA and search

- closed restaurant always rejects order;
- published hours crossing midnight display correctly;
- `is_open` vs clock-time policy tested explicitly;
- city case normalisation and unsupported city handling;
- city-centre ETA disclosed;
- prep+distance formula exactly reproducible;
- requested ETA threshold is enforced;
- unknown rating stays unknown;
- no-match sample intents remain no-match;
- search ranking puts exact relevant dish above unrelated matches;
- alias collision is resolved or clarified.

### Cart and confirmation

- one restaurant per cart;
- add/set/remove semantics, two tabs, concurrent requests;
- old confirmation revoked by new preview;
- expired, used, revoked, other-user, stale version, price change and address change;
- double-click and request timeout after commit;
- transaction rollback doesn't leave partial order;
- duplicate event/status cannot be written;
- response lost after successful order is reconciled through order history;
- cart clears atomically only after successful order commit.

### MCP and authentication

- no token, malformed token, expired token, revoked token;
- user A cannot access user B's cart/order/group;
- no tool allows caller-supplied user ID;
- invalid Origin rejected where required;
- token never appears in logs or URLs;
- tool schemas are correct and error codes stable;
- `place_order` without valid preview ID always fails;
- real Inspector/assistant flow works on the deployed URL.

### AI, streaming and conversation

- Gemini timeout, 429, 5xx, invalid JSON, missing fields, invented IDs and low-confidence parse;
- one bounded repair then safe fallback/clarification;
- LLM down still allows browse/cart/order;
- multi-turn corrections and multiple actions;
- stream stop, partial response, dropped stream, replayed message ID;
- no fake tool trace, success or cart result;
- no prompt or private model reasoning in UI logs.

### UI and device

- 360px, tablet and desktop layouts;
- keyboard-only and screen reader;
- focus and modal handling;
- offline mode disables writes;
- session expires mid-checkout;
- mobile keyboard doesn't cover composer;
- mic permission denied and unsupported browser;
- image slow/fail/invalid; layout shift prevented;
- refresh on each screen and browser back;
- stale data in two tabs;
- group invite expiry, guess/rate attack, owner leave, member remove, late edit.

### Operations and availability

- DB timeout/pool exhaustion;
- Neon compute wake/reconnect and migrations;
- process crash/restart during order simulation;
- bad deploy/rollback;
- LLM provider outage/quota exhausted;
- weather API outage/stale response;
- app restart preserves orders, groups and due-time state;
- production health and deployment smoke.

## 13.2 Security baseline

- Passwords hashed with Argon2id or a reputable current password-hashing library; never plain text.
- Web session: HttpOnly, Secure, SameSite appropriate cookie with CSRF protection and Origin validation; use same-origin deployment where possible.
- MCP/API bearer tokens stored as hashes, with expiry/revocation and least privilege.
- No secrets in repository, frontend, logs, issue screenshots, test fixtures or docs.
- Ownership filters applied server-side on every resource query.
- Parameterised SQL and schema validation at every API/tool boundary.
- CORS allowlist, trusted host handling, secure headers, request size limits and rate limiting.
- Redact PII, tokens, addresses and sensitive free text from logs/telemetry; collect only what is needed.
- Protect invite URLs with high entropy, expiry, rate limits, revocation and minimal returned data.
- Use dependency lockfiles and run dependency/security checks; review licences for any copied code/assets.
- No raw restaurant description sent to any LLM or external tool client.
- Run automated XSS, IDOR, auth bypass, replay, CSRF/CORS and injection tests.

## 13.3 Stable errors and failure semantics

Use structured errors with `code`, safe `message`, optional `field`, actionable `suggestion` and request ID. Avoid exposing stack traces. Distinguish `not found` from `not authorised` where it prevents ID enumeration. Keep error semantics consistent in REST and MCP.

- `401`: reauthenticate and return user to same route.
- `403`: access denied or origin/token scope violation.
- `404`: resource absent or not visible to current user.
- `409`: cart conflict, stale version, duplicate signup or state conflict.
- `422`: invalid request/unsupported city/quantity/schema.
- `429`: rate limit with sensible retry guidance.
- `5xx`: safe retry after refetch; no assumption that write did not happen.
- LLM errors: browse/cart remain accessible; safe text fallback.
- Weather errors: time-only suggestions.
- Image error: dish-name placeholder.
- SSE error: reconnect and fetch canonical state.

---


# PART 14 — EXTERNAL SERVICES, SECRETS, DEPLOYMENT AND OPERATIONS

## 14.1 Required external services

### GitHub — public repository and commit history

- Create a fresh public repository after the brief unlock if one does not already exist and satisfies the exact rule.
- Use a clear name, e.g. `twiggy-genie` (owner confirms the final slug).
- Commit in small, understandable units from the beginning: docs, data importer, schema, auth, policy, commerce, MCP, UI, AI, tests, deploy.
- Use a `.gitignore` for `.env`, keys, local databases, build artefacts, caches and generated secrets.
- Do not squash away the history that demonstrates development; do not fabricate commits or claim work from a different person.
- Include `README.md`, `ARCHITECTURE.md`, `.env.example` with placeholder names only, migrations, tests, licence and asset provenance.
- Before making repository public, scan history and current files for secrets, private uploads and licensed assets.

### Neon — hosted PostgreSQL

- Create a production project in an appropriate region for latency and account limits.
- Use the **pooled `-pooler` connection string** for ordinary application runtime.
- Use a **direct connection string** for migrations, dump/restore and other session-dependent tasks.
- Keep secrets in local environment and deployment secret store.
- Run migrations from empty database and verify fresh seed counts 120/3,000.
- Test connection pool sizing, wake/reconnect, timeouts and backup/restore.
- Do not rely on local filesystem or in-memory state for carts, orders, events, groups or pending confirmations.

### Google AI Studio — Gemini API

- Create the API key through Google AI Studio's API Keys page.
- Store it only as backend `GEMINI_API_KEY`.
- Select a current available model with structured output/function-calling capability after checking price, limits and latency; configure the model ID, not a guessed name, in environment/config.
- Set explicit cost ceiling, request rate limits and timeout/retry policy.
- Test invalid key, quota exceeded, 429, 5xx, timeout, malformed response and model unavailability.
- The model is not called from the browser.

### Hosting — Render or an owner-approved equivalent

The submitted live link must stay available through 31 January 2027. Render's current free web-service documentation states that free web services spin down after 15 minutes without inbound traffic and can take about a minute to spin up; free Render Postgres expires after 30 days. Therefore:

- Do not host the evaluator-facing backend on a free sleeping web instance if that would make the link appear broken/cold-start for evaluation.
- Use Neon for persistent PostgreSQL rather than an expiring free Render Postgres database.
- Choose an always-on paid web service or a verified alternative whose plan remains available through the required period; confirm billing with the owner.
- Static frontend hosting may be separate, but keep auth cookie/CORS/origin design deliberate. A single FastAPI service serving the Vite build on the same origin is the simpler default unless there is a clear reason for a split.
- Health endpoint, startup migrations strategy, logs, persistent DB, SSL/HTTPS, environment variables, deployment rollback and uptime checks are mandatory.
- Store food image files in committed static assets or a proper object storage/static host, never on ephemeral service disk.

### Weather provider

Open-Meteo is the proposed initial provider, not an unconditional dependency. Its current free API terms describe non-commercial use, fair-use limits and CC BY 4.0 attribution; check whether the competition/demo deployment qualifies and whether use is still allowed. If the project is commercial/promotional under the provider's definition, select an authorised plan/provider or deliver time-only suggestions. Keep weather behind `WeatherProvider` adapter and cache only within permitted terms. Show the provider attribution next to weather-derived suggestions.

### MCP client access

The required brief allows a real client such as MCP Inspector, Cursor or Claude Desktop. Prove one real client works with the deployed endpoint. ChatGPT custom MCP connections currently depend on an eligible Business or Enterprise/Edu workspace and the workspace's admin/permission settings; current OpenAI documentation explains connection setup, tool publishing and OAuth refresh-token requirements. Do not assume a personal consumer account is eligible. Confirm the owner's actual workspace permissions and OAuth setup when Phase 8/13 reaches this. ChatGPT custom-app capability is an optional client-specific integration; a working MCP endpoint plus a tested required client is still the base contract.

## 14.2 Environment variables

Create `.env.example` with placeholders only, and a typed settings module that validates required values at startup. Names may be adjusted to existing code but must be documented:

```dotenv
APP_ENV=development
APP_SECRET=replace-with-a-long-random-secret
TOKEN_SECRET=replace-with-a-different-long-random-secret
DATABASE_URL=postgresql+psycopg://...-pooler...   # runtime pooled connection
DATABASE_MIGRATION_URL=postgresql+psycopg://...   # direct connection for Alembic only
GEMINI_API_KEY=
GEMINI_MODEL=
GEMINI_TIMEOUT_SECONDS=20
GEMINI_MAX_OUTPUT_TOKENS=
GEMINI_DAILY_BUDGET=
CORS_ORIGINS=http://localhost:5173
APP_BASE_URL=http://localhost:8000
MCP_PUBLIC_URL=http://localhost:8000/mcp
ORDER_CONFIRMATION_TTL_SECONDS=300
ETA_SPEED_KMH=20
STRICT_HOURS_ENFORCEMENT=false
WEATHER_PROVIDER=
WEATHER_API_KEY=
```

Do not expose backend-only values through frontend `VITE_` variables. Never commit `.env`. For production, set secrets in the host dashboard and rotate any key that was ever accidentally committed or pasted into a public location.

## 14.3 Deployment architecture

Default to one public application origin:

- React/Vite build served by FastAPI (or same-origin reverse proxy) so web session cookies and CSRF controls are straightforward.
- `/api/*` for REST.
- `/mcp` for MCP Streamable HTTP.
- `/health/live` for process liveness and `/health/ready` for DB/dependency readiness (do not expose secrets).
- static image assets with stable cache headers.
- Neon PostgreSQL external database.

If a separate static frontend is selected, document cross-origin cookies, `SameSite=None; Secure`, CSRF double-submit/token, CORS allowlist and credential behaviour; test in real browsers. Do not put session/MCP tokens into localStorage solely for convenience.

Deployment pipeline:

1. lint, typecheck, unit/integration tests;
2. build Vite frontend;
3. verify migrations and seed command in staging/preview;
4. deploy backend/frontend;
5. health and readiness checks;
6. live token creation and test auth;
7. live search and menu;
8. live MCP connection and test order;
9. live Genie chat/preview/approval;
10. live image fetch and mobile UI smoke;
11. check logs, quotas, uptime and DB persistence;
12. preserve previous known-good deploy for rollback.

Never run destructive seed or migration automatically on each web worker startup. Use explicit deploy/release command and migration lock/strategy. Do not run multiple simulator loops on multiple workers unless coordination makes duplicate work impossible. If one worker is assumed, state it and test host scaling configuration.

## 14.4 External-service references (verify again at implementation)

- Google AI Studio Gemini API setup: https://aistudio.google.com/docs/get-started
- Neon connection pooling: https://neon.com/docs/connect/connection-pooling
- Render free service limitations: https://render.com/docs/free
- Render FastAPI deployment: https://render.com/docs/deploy-fastapi
- MCP Streamable HTTP transport specification: https://modelcontextprotocol.io/specification/2026-07-28/basic/transports
- ChatGPT custom MCP server connection and workspace eligibility: https://help.openai.com/en/articles/12584461-connecting-custom-mcp-servers-in-chatgpt
- ChatGPT Apps SDK: https://help.openai.com/en/articles/12515353-building-with-the-apps-sdk
- Open-Meteo terms: https://open-meteo.com/en/terms

These are live external documents and may change. Antigravity must verify current SDK/model/pricing/usage limits at the phase where the service is integrated, record the checked date, and not use an outdated model name or API example.

---

# PART 15 — TESTING, EVALUATION, PERFORMANCE AND DOCUMENTATION

## 15.1 Test pyramid

### Unit tests
- pure policy functions;
- diet and allergen intersections;
- restriction guard and negation cases;
- price and ETA calculations;
- confirmation expiry/hash/version checks;
- search normalisation/aliases/RRF/ranking;
- simulator transition logic;
- group participant ownership;
- token hash/authentication helpers;
- image manifest validation.

### API integration tests
- use PostgreSQL (not only SQLite) for behaviour that depends on Postgres types, locking, trigram/full-text search and constraints;
- auth and profile isolation;
- search and menus;
- cart mutations and transaction conflicts;
- preview/place/replay/expiry;
- simulator restart/catch-up;
- MCP tool invocation and auth context;
- Gemini adapter with deterministic test doubles plus live smoke test;
- group join and owner/member isolation.

### MCP protocol tests
- MCP Inspector and one real available client;
- initialize/capabilities/tool discovery;
- correct schemas and structured outputs;
- bearer auth and error mapping;
- real search → menu → add → cart → preview → place → track → cancel lifecycle where state allows.

### Frontend component and E2E tests
- React Testing Library/Vitest for components;
- Playwright for browse, filter, restaurant/menu, add cart, cart conflict, checkout, order, cancel, track, Genie, voice fallback, profile change, group and images;
- use seeded real test DB or isolated test fixture; mocks only in component-level tests, never as production API data;
- screenshots across 360px, tablet and desktop; review all major pages manually.

### Live tests
The official requirements that depend on the public endpoint must be verified against the deployed URL. Local green tests alone do not prove live completion.

## 15.2 Evaluation dataset and reproducible report

- Run all 40 official sample intents end-to-end where applicable.
- Add 15–20 unseen tests covering typos, Hinglish/Tamil-English, contradiction, ambiguous quantity/budget, profile vs order restrictions, corrections, groups, no-result and prompt injection.
- Preserve the official hidden 15 MCP test expectation as a protected test focus. Do not claim to have run hidden tests unless organisers actually ran them or exposed them.
- Evaluate task success and safety independently. A task that fails safely is different from an unsafe success.
- Report success rate, hard-constraint violation count, empty-result correctness, clarification accuracy, average tool calls, p50/p95 latency, LLM tokens and estimated cost; include numerator/denominator/query counts.
- Report per-intent status and failures, including at least one honest failure and a fix for the walkthrough.
- Reproduce with one documented command, e.g. `python -m scripts.run_evals --suite official+unseen --report reports/latest.json`.
- Do not fabricate, extrapolate or round misleadingly. Do not use dev data to claim holdout performance.

## 15.3 Performance and reliability goals

Set explicit SLOs after measuring the real host and dataset; do not invent performance claims before measurement. At minimum:

- ordinary structured search should not call the LLM unless language interpretation genuinely requires it;
- common SQL paths must be indexed and avoid N+1 queries;
- bounded page sizes and safe sort options;
- connection pool timeouts and health checks;
- SSE must not hold DB connections open while a client listens;
- chat/tool execution has finite deadlines and safe retry budget;
- API writes are idempotent or have a reconciliation path;
- load test realistic concurrency and confirm no duplicate orders or cross-user access;
- monitor DB connection count, error/timeout rates, LLM token/cost, endpoint latency and uptime.

## 15.4 Required project documentation

Maintain and update these files as implementation progresses:

- `README.md` — overview, screenshots, features, setup, environment variables, test commands, eval command/results, live link, MCP test-token/setup instructions, honest limitations.
- `ARCHITECTURE.md` — diagrams, data flow, components, trust boundaries, DB model, search, confirmation, MCP, simulator and deployment.
- `docs/COMPETITION_REQUIREMENTS.md` — exact official requirements and requirement-to-code/test traceability.
- `docs/DATA_DICTIONARY.md` — source fields, semantics, anomalies, provenance and what is absent.
- `docs/SEARCH_AND_EVALUATION.md` — retrieval options, benchmark protocol/results, no-RAG rationale and thresholds.
- `docs/API_CONTRACT.md` or generated OpenAPI link — endpoints, schemas and stable errors.
- `docs/MCP.md` — URL, tools, auth, token, real client setup and limitations.
- `docs/AI_AGENT.md` — intent schema, tools, approval path, prompts at a safe high-level, fallback and model configuration.
- `docs/SECURITY.md` — threat model, ownership, token, injection, secret and rate-limit controls.
- `docs/UI_UX_SPECIFICATION.md`, `docs/DESIGN_SYSTEM.md`, `docs/SCREEN_TO_API_MATRIX.md`, `docs/INTERACTION_SPECIFICATION.md`.
- `docs/IMAGE_SYSTEM.md`, `docs/IMAGE_COVERAGE_REPORT.md` — source/terms and verified state.
- `docs/TEST_PLAN.md`, `docs/EVAL_REPORT.md`, `docs/EDGE_CASE_REGISTER.md`.
- `docs/DEPLOYMENT.md`, `docs/OPERATIONS.md`, `docs/KNOWN_LIMITATIONS.md`.
- `docs/WALKTHROUGH.md` — 15–20 minute narrative, architecture decisions, one failure/fix, exact demo flow.

Do not allow generated docs to drift from code. Each phase must update the relevant documentation.

---


# PART 16 — ANTIGRAVITY EXECUTION RULES

Before every phase, Antigravity must:

1. Read the complete phase prompt and relevant sections of this master guide.
2. Check the current Git branch, working tree, last known-good commit and test status.
3. Identify exactly which files it expects to touch and why.
4. Avoid destructive edits. Do not delete an existing implementation until replacement behaviour is tested.
5. Make small commits with clear messages after a verified milestone, not one giant final commit.
6. Run existing regression tests before and after the change.
7. Report changed files, commands run, actual test counts, failures and any unverified items.
8. Update requirements/feature traceability and docs.
9. Ask the owner only for a phase-specific decision/credential that is genuinely blocking. Do not repeat answered questions.
10. Stop at the phase exit gate and request the next phase prompt. Do not jump ahead and leave broken dependencies behind.

Antigravity may use available AI subagents for independent research, audit or test analysis only if the environment supports them. Do not have multiple agents edit the same files at the same time. The buildathon is solo; AI assistance is allowed by the supplied rules, but the owner must understand and own the result.

If the repository or docs disagree with this guide, report the discrepancy with file/line evidence and propose a safe resolution. Do not silently overwrite source documents or weaken requirements.

---

# PART 17 — PHASE PROMPTS (COPY AND PASTE ONE AT A TIME)

Each prompt below is a complete instruction for the current phase. Paste the prompt only after the previous phase has passed its exit gate. The full Parts 1–15 remain the permanent project context.

## PHASE 0 — WORKSPACE, SOURCE INTAKE AND GITHUB REPOSITORY

**When to use:** First Antigravity task, before code changes.

```text
You are starting Twiggy Genie. Read TWIGGY_GENIE_ANTIGRAVITY_MASTER_EXECUTION_GUIDE.md completely before acting.

TASK: Establish the correct project workspace, inventory all supplied inputs and prepare the public GitHub repository. Do not implement product features yet.

1. Identify the current workspace and repository root. If an existing Twiggy repository is already present, inspect it and do not create a duplicate.
2. Locate and inspect every source file listed in Section 0.3, especially:
   - `twiggy_product_experience (1).zip`
   - `twiggy_genie_plan (1).zip`
   - `twiggy_images_prepared.zip`
   - `BUILD_PLAN (1).md`
   - `ARCHITECTURE_REVIEW.md`
   - `TRACEABILITY.md`
   - `UI_UX_SPECIFICATION (1).md`
   - `IMAGE_PROMPTS (2).md`
   - official problem statement / pasted rules
   - supplied design reference images.
3. Extract ZIPs into a clean `docs/reference/` or equivalent structure without modifying their originals. Create a source inventory with ZIP member lists and checksums.
4. Verify that the official dataset ZIP is present. If absent, identify the exact missing dataset and ask the owner to download/supply it from the URL in the official problem statement. Do not reconstruct it from summaries.
5. Create or confirm the required fresh public GitHub repository. The public repository must be created after the brief unlock. If GitHub CLI or GitHub integration is authenticated, you may prepare the repository creation command, but ask the owner to approve the repo name/owner and remote creation. Never request a password or personal token in plain text. If no authenticated integration exists, give the owner exact GitHub UI steps.
6. Before the first push, create `.gitignore`, `.env.example` containing placeholders only, and scan current files/history for secrets. Never upload local `.env`, tokens or unlicensed assets.
7. Add this master guide and original planning/reference docs to the repository in an organised way. Do not copy generated design mockups into the product as live screen assets.
8. Establish branch/main strategy and a meaningful initial commit. Preserve any existing meaningful history.
9. Do not invent implementation status from the docs. Record the source document's reported status separately from repository status.

OUTPUT:
- repository path, Git remote, branch and public visibility status;
- exact source files found/missing and extracted ZIP contents;
- dataset availability;
- secrets scan result;
- repo structure and initial commit hash;
- any owner action required.

STOP after intake/repository readiness. Do not start implementation. Ask for Phase 1 only after this phase is complete.
```

**Owner decision in this phase:** final GitHub repository owner/name and confirmation to create/publish the repository if one does not already exist. No Gemini, Neon or hosting secrets yet.

## PHASE 1 — COMPLETE REPOSITORY AND DOCUMENTATION AUDIT

**When to use:** Once Phase 0 sources and repo are ready.

```text
Perform a read-only, evidence-based audit of Twiggy Genie. Read the master guide, all extracted docs, all 17 files inside `twiggy_product_experience (1).zip`, the plan ZIP, Build Plan V3, architecture review, traceability and actual source code. Do not implement changes in this phase.

1. Inspect the full repository: backend, frontend, tests, migrations, scripts, configs, deployment files, assets, branches and Git history.
2. Run existing tests and record exact commands, test counts and failures. Do not fix tests in this phase.
3. Inspect the dataset and run `scripts/audit_dataset.py` (or create only an audit harness if the script is not in the repo). Verify counts, fields, IDs, relationships, price/allergen CSV-vs-JSON consistency, 46 concepts, variant mapping, injected descriptions, closed restaurants, hours and 40 intents.
4. Determine actual implementation status for each mandatory requirement M1–M6, G1–G3, every official bonus, and every extra. Use states: not present / partial / implemented but untested / locally tested / live verified. Code presence alone is not “complete”.
5. Compare code to the exact `/api/eval/token` contract and eight MCP tool contract.
6. Audit database schema, auth, per-user ownership, policy, transactions, idempotency, ETA, cart/order, simulator, MCP auth, tool schemas, Gemini, streaming, UI mapping, image mapping, deployment and README.
7. Inspect all image ZIP contents. Confirm `twiggy_images_prepared.zip` is prepared but has no final photos. Check manifest coverage and any mismatch between old `IMAGE_PROMPTS (2).md` and the prepared `images/PROMPTS.md`.
8. Identify conflicts between old docs and V3; apply the hierarchy in Section 0.2 and list decisions. Do not discard non-conflicting earlier features.
9. Produce an audit matrix linked to requirement IDs, files, symbols/endpoints, tests and evidence.
10. Rank risks by severity, dependency and estimate. Do not overpromise completion times.

DELIVERABLES:
- `docs/PROJECT_AUDIT.md`;
- `docs/IMPLEMENTATION_STATUS.csv` or Markdown matrix;
- `docs/COMPETITION_REQUIREMENTS.md` traceability;
- baseline test report;
- exact missing owner inputs and questions.

Do not change product code or tests. STOP and ask the owner to review the audit before Phase 2.
```

**Owner input at this stage:** answer any repository-level decision still missing from Phase 0. Do not ask for external API keys yet.

## PHASE 2 — ARCHITECTURE, API, DATA CONTRACT AND UI DESIGN FREEZE

**When to use:** After reviewing and approving Phase 1 audit.

```text
Use the audited repository as the starting point. Consolidate the final architecture and product contracts before broad implementation. This is a design/specification phase; make only documentation and non-destructive scaffold changes.

1. Create a requirement-to-module-to-API-to-screen-to-test matrix for every mandatory item, G1–G3, all official bonuses and agreed extras.
2. Finalise the modular-monolith architecture, deployment topology, module boundaries, error model, auth modes and trust boundaries.
3. Finalise Postgres entity relationships, constraints, indexes, migrations strategy, idempotency and transaction/locking approach.
4. Finalise exact REST endpoint schemas and MCP tool input/output schemas. Ensure the eval token contract and bearer identity are correct.
5. Finalise diet/allergen/three-lifetime restriction policy and tests before writing agent prompts.
6. Finalise ETA formula and city-centre fallback, configured speed and the policy for published hours vs `is_open`.
7. Finalise search pipeline and benchmark protocol. Explicitly document why RAG/vector DB/chunking are not the default for 46 concepts with no dish descriptions. Keep embeddings as a benchmark-gated experiment, not an unmeasured requirement.
8. Finalise order preview/confirmation snapshot/hash, acknowledgement, cart lock, single-use consume, replay and simulator contract.
9. Complete the visual designs for all S01–S21 screens, responsive layouts, interaction states and API mappings. Use the supplied product-experience ZIP and mockup images as direction. Ensure the later food-photo requirement supersedes any older “No photos” design decision.
10. Finalise the food image manifest contract and production workflow; no photo files are assumed present.
11. Define the AI intent schema, allowed tools, clarification policy, event stream, Gemini adapter contract and LLM-down behaviour.
12. Define bonus/extras acceptance and implementation dependencies.
13. Write architectural decision records (ADRs) for meaningful trade-offs.

DELIVERABLES:
- updated `ARCHITECTURE.md` and architecture diagram;
- `docs/COMPETITION_REQUIREMENTS.md`;
- `docs/API_CONTRACT.md`;
- `docs/DATA_DICTIONARY.md`;
- `docs/SEARCH_AND_EVALUATION.md`;
- `docs/SECURITY.md`;
- final `docs/UI_UX_SPECIFICATION.md`, `DESIGN_SYSTEM.md`, `SCREEN_TO_API_MATRIX.md`, `INTERACTION_SPECIFICATION.md`;
- `docs/FEATURE_TRACEABILITY.md` and `docs/EDGE_CASE_REGISTER.md`;
- `docs/IMPLEMENTATION_ROADMAP.md`.

List all unresolved owner decisions. Do not silently choose paid services, expose secrets or change the evaluator contract. STOP for owner review before Phase 3.
```

**Owner decisions in this phase:** approve the original Twiggy visual identity direction and the single-service deployment default. Do not ask for credentials until their phase.

## PHASE 3 — DATABASE FOUNDATION, IMPORT, AUTH, PROFILE AND MILESTONES 1A/1B

**When to use:** After Phase 2 architecture and contract approval.

```text
Implement the foundation using the approved architecture. Preserve existing working code and tests; do not rewrite for stylistic reasons.

SCOPE:
1. PostgreSQL schema and Alembic migrations from an empty DB.
2. Reproducible, idempotent importer for original dataset JSON/CSV; preserve all source IDs.
3. Dataset validation and seed report; exact 120 restaurant / 3,000 dish counts and six cities.
4. Signup/login with secure password hashing, email uniqueness/case-insensitive handling and duplicate signup returning 409.
5. Profile and address models/API; diet, allergens, city, budget and default city-centre location logic.
6. Secure web session/cookie and CSRF/Origin design (same-origin by default).
7. Evaluation token endpoint exact contract; token hash and bearer-auth context for MCP.
8. Rate limiting for login and evaluation-token endpoint; ensure ordinary evaluator requests are not blocked.
9. SQL connection pooling and health checks; runtime pooled Neon connection, direct migration connection when owner provides credentials.
10. Error schema, request IDs and redacted structured logs.
11. Search API foundations and profile edit; menu API scaffold where this gate requires it.
12. Add test cases F1–F4 and auth/data ownership tests.

Do not fabricate restaurant descriptions or data fields. Never return injected restaurant description. Do not expose secrets in logs.

For local development, continue with the configured local PostgreSQL if available. Ask the owner for Neon project/connection strings only when ready to test the hosted DB. Explain exactly where the values must be entered; never put credentials in this prompt or Git.

EXIT GATE:
- migrations succeed from empty DB;
- seed import is idempotent and count report matches verified data;
- signup/login/profile/eval token work;
- token is accepted as bearer for protected API test context;
- cross-user reads/writes fail;
- F1–F4 and existing tests pass on PostgreSQL;
- live hosted DB checks pass once credentials are configured.

Update README, ARCHITECTURE, migrations docs and traceability. Report actual results. STOP at gate.
```

**Owner input in Phase 3:** Neon account/project and database connection values. Enter the pooled runtime URL and direct migration URL in local secret storage and deployment dashboard, never in code or chat.

## PHASE 4 — SEARCH, SQL, ONTOLOGY, FILTERING AND BENCHMARK

```text
Implement the complete search and retrieval system described in Part 6. Start with the actual seeded PostgreSQL dataset and the 46 concepts.

1. Implement deterministic normalisation for city, names, spelling, variant labels and query filters.
2. Build a reviewed, version-controlled 46-concept ontology with aliases and provenance. Assert all 46 concepts exist and alias collisions are explicit.
3. Implement exact matching, PostgreSQL full-text and pg_trgm search. Preserve exact match priority.
4. Implement strict QueryIntent schema and closed-list concept selection through Gemini only when needed; for now allow a deterministic fallback while Gemini integration is pending.
5. Implement guard/context merge for diet, allergens, order restrictions, profile, group participants, price scope and ETA.
6. Filter in SQL by real city, open flag, concept ID, diet/Jain, allergens, price, rating, spice, cuisine and ETA. Do not filter only in the frontend.
7. Implement RRF (k=60 as a measured starting point), rank eligible candidates, collapse variants where appropriate and diversify restaurants.
8. Implement clear empty-result reasons and safe fallbacks. Preserve every deliberate no-result fixture.
9. Create approximately 120 labelled search queries, including official 40 intents and unseen dev/holdout split. Split before alias/weight tuning.
10. Run comparisons A–D (exact, aliases, full-text/trigram, LLM closed-list + RRF). Run E embeddings only if the benchmark can evaluate it honestly. Use the agreed adoption gate: ≥5 percentage point held-out Recall@5 improvement, zero policy violations and <300ms p95 latency increase. Do not deploy a vector database unless proven necessary.
11. Report query counts, Recall@5/10, Precision@5, MRR, NDCG@5, exact accuracy, empty-result correctness, violations, p50/p95, tokens/cost.
12. Test SQL indexes/query plans and avoid N+1 queries.

Do not create fake descriptions, do not index malicious restaurant descriptions and do not claim RAG. The default architecture is SQL + lexical/fuzzy retrieval + curated ontology + controlled LLM concept selection. If embeddings lose the benchmark, document the losing result and do not ship them.

EXIT GATE: all search and no-result fixtures pass, zero policy violations, benchmark reproducible, schema/data source/provenance documented. Update traceability and stop for review.
```

**Owner input in Phase 4:** approve any ontology tags/aliases Antigravity cannot confidently source. It should present proposed values with provenance instead of silently inventing them.

## PHASE 5 — CART, PREVIEW, CONFIRMATION, ORDERS, CANCELLATION AND SIMULATOR

```text
Implement complete real commerce transactions from Part 7. Do not use mock carts/orders.

1. Cart CRUD with add/increment, set quantity, set 0 remove, one restaurant per cart and explicit replace confirmation.
2. Revalidate policy on add, view/menu output, preview and final place-order.
3. Enforce server-side unit/line/subtotal total; no invented fee/tax/coupon.
4. Lock cart row for all cart/order writes; version every mutation.
5. Preview includes item snapshot, price, total, ETA basis, address, restriction warnings, cross-contact warning, required acknowledgement, expiry and confirmation ID.
6. Confirmation is unguessable, user/cart/version/hash bound, short-lived, revocable, single-use.
7. On any cart/profile/address/price/availability/policy change, revoke stale preview.
8. Place order atomically: lock cart, claim confirmation, revalidate all state, require ACK for >₹2,000, insert order/order-items/event and clear cart in one transaction.
9. Idempotency and lost-response recovery: one confirmation cannot create two orders; retry returns same order or stable consumed result.
10. Implement cancel only in approved lifecycle states.
11. Implement persistent simulator due times and conditional transition writes; unique `(order_id,status)`; catch up on track/read after process restart.
12. Add complete test matrix: concurrent order, double click, stale price, changed address, expired/reused/other-user ID, invalid quantity, cart conflict, closed restaurant, allergy/diet, above-₹2,000, server restart.
13. Expose the API contract; all responses and errors are stable and typed.

EXIT GATE: all local PostgreSQL integration tests pass; run a live hosted DB order lifecycle after deployment is available; no duplicate order or policy violation. Update README/traceability and stop.
```

**Owner input in Phase 5:** none unless the selected ETA speed or hours policy still requires approval; do not change approved values without asking.

## PHASE 6 — MCP STREAMABLE HTTP SERVER AND REAL CLIENT TEST

```text
Implement the official MCP integration using the current official Python SDK and current Streamable HTTP specification. Endpoint must be `/mcp`.

1. Implement all 8 required tools with typed schemas and structured outputs.
2. Reuse the exact shared commerce services and policy. No MCP-only shortcut.
3. Resolve user identity only from verified bearer-token context. No caller-supplied user_id.
4. Implement token issue/list/revoke/expiry and hash-at-rest. Show raw token only once in UI.
5. Do not return injected description, raw internal profile secrets or another user's information.
6. Enforce cart/order/group ownership and every diet/allergen/budget/closed/confirmation rule.
7. Support add/set/remove via `add_to_cart` mode `add|set`, set-zero removal and explicit replace.
8. Map stable backend errors into stable MCP tool errors with safe descriptions.
9. Validate Origin per current MCP security requirements. Do not log bearer tokens.
10. Pin MCP SDK/version. Verify Streamable HTTP transport compatibility; don't copy old HTTP+SSE transport snippets without testing.
11. Run protocol integration with MCP Inspector. Then ask the owner which available real client can be tested (Cursor, Claude Desktop, other compatible assistant). Complete a real authenticated search-to-order flow against the hosted URL.
12. Test unauthenticated, invalid, expired, revoked and cross-user tokens; replayed/stale confirmation; malicious description records.
13. Document exact endpoint and test-token instructions in README and `docs/MCP.md`.

ChatGPT integration must be treated as a separate compatibility/authorization task. Check current account/workspace eligibility, admin permissions and OAuth configuration. Do not claim ChatGPT support until a real ChatGPT custom MCP connection is configured and tested.

EXIT GATE: all eight tools are discovered and work in Inspector; at least one supported real MCP client completes a real flow on the public endpoint; no hidden-test-relevant policy violation; documentation matches runtime schemas. Stop.
```

**Owner input in Phase 6:** which real MCP client account is available, plus any workspace/admin permission needed. If ChatGPT is unavailable, use Inspector + another compatible client and record that ChatGPT-specific test is pending; do not fake it.

---

## PHASE 7 — GEMINI ADAPTER, GENIE AGENT AND CONVERSATION STATE

```text
Build the Genie AI experience on the tested commerce/MCP foundation. Read Parts 8–9 and the AI Experience Specification first.

1. Implement a provider-independent LLM interface and Gemini API adapter in backend only.
2. Ask the owner for a Gemini API key through Google AI Studio, selected model, usage ceiling and approval for any secondary provider. Do not ask until the adapter is ready. Tell the owner to store `GEMINI_API_KEY` in local ignored environment and deployment secrets.
3. Verify the current Gemini model supports the intended structured output/function-calling pattern. Check current model lifecycle, pricing, rate limits and API SDK. Use configurable model ID and pinned dependencies.
4. Implement strict `QueryIntent` schema and closed 46-concept vocabulary. Reject invented IDs, malformed JSON and unknown fields. Keep identity/price/policy/availability in backend.
5. Implement guard → LLM parse → context merge → clarify/act decision → shared commerce tools → result validation → response construction.
6. The model may call read/search/cart-edit/preview tools only through the orchestrator. It must not call final `place_order` autonomously.
7. Implement pending-preview state and deterministic approval handler: exact preview readback, clear yes or button click, no edits, not expired, no changed cart. “Yes, but…” is an edit. Over ₹2,000 needs separate acknowledgement.
8. Persist conversation/messages and last displayed result order for reliable follow-ups.
9. Implement one-question clarification policy and multi-turn edits, corrections, referents, budget scope, group person ownership and restriction lifetime handling.
10. Implement graceful timeout/429/5xx/schema error handling, one bounded repair, fallback to safe rules-only mode and LLM-down banner. Browsing/cart/order UI must continue to work without Genie.
11. Implement G1 streaming with versioned events and readable real tool trace. Never expose hidden reasoning, prompts, keys or raw stack traces.
12. Use safe context serialization: restaurant descriptions never reach Gemini; only necessary verified fields and closed concept list are sent.
13. Add prompt-injection, malformed response, LLM-off, multi-turn, correction, no-result and order approval tests.
14. Measure latency, model use, token counts/cost and failure rates.

EXIT GATE: two complete multi-turn conversations with edits work locally and on live backend; all restrictions and preview approval tests pass; LLM-off browse/commerce path passes; stream trace reflects real tools. Update docs. Stop.
```

**Owner input in Phase 7:** Gemini API key, chosen current model (Antigravity should recommend options with current price/latency/limits), monthly or total test budget, and whether one fallback provider is authorised. The key is entered in secret storage, never placed inside the repository.

## PHASE 8 — HIGH-FIDELITY FRONTEND AND FULL BACKEND INTEGRATION

```text
Implement the full Twiggy web application as a real, integrated food-commerce product. Use all design and product docs inside `twiggy_product_experience (1).zip`, the original UI specification and the supplied visual concept images. The owner's explicit requirement for food photos supersedes the older `DESIGN_DECISIONS.md` row that said “No photos”.

1. Implement the React/TypeScript/Vite application and shared design tokens/components. Use the approved green/amber/cream Twiggy identity, refined typography, consistent spacing, accessible controls and premium food-commerce presentation.
2. Build S01–S21 from Part 10. Do not leave any requested core screen out. Match every screen to its API in `SCREEN_TO_API_MATRIX.md`.
3. Build navigation for desktop/tablet/mobile; ensure 360px minimum one-column responsive layout. Use persistent cart summary and the Genie/standard browse paths.
4. Build restaurant/dish/search cards using API fields only. Handle missing rating, missing restaurant photo and unknown data honestly.
5. Integrate authentication and profile; use secure same-origin cookie/CSRF design approved in architecture. Never expose bearer tokens in browser localStorage unless architecture is explicitly reviewed and owner approved.
6. Wire search, filters, restaurant menu, dish detail, add/set/remove cart, cart conflict, preview, place, tracking, cancel, history, profile, memory, token management, group, Genie and suggestions to actual APIs.
7. Use TanStack Query or an equivalent server-state manager. The server owns cart, totals, availability and order status. Refetch on focus/reconnect and after mutations. Use request abort, stale version handling and proper invalidation.
8. Implement loading skeletons, empty states, inline errors/Retry, offline banner, session expiry, LLM-down state, stale preview, expired confirmation, duplicate click, lost response and stream reconnect.
9. No hardcoded mock restaurant, dish, rating, price, ETA, order or AI response in production pages. Storybook/component-only fixtures are allowed when clearly isolated from runtime API.
10. All buttons/forms/actions must be real. Disabled controls explain why. Only show success after backend response. Do not show map/tracker elements without actual data.
11. Add Playwright journeys for browse-to-order, search filters, profile restrictions, Genie order, order track/cancel, group join and failures. Test desktop, tablet and mobile screenshots.
12. Run accessibility checks (axe plus manual keyboard and screen-reader review), focus handling and reduced motion.
13. Update docs and traceability after every screen group.

Build front-end by functional slices: shell/auth/profile; discovery/menu; cart/preview/orders; Genie; profile/memory/connect/group; context/voice. A screen is complete only when its API integration and all states pass.

EXIT GATE: all mandatory UI journeys are connected to real backend; no dead controls; no mocks in production; Playwright and accessibility checks pass on major breakpoints; live smoke test succeeds. Stop.
```

**Owner input in Phase 8:** approval of a visual review build and any final brand/font asset choices. Do not ask for a second architecture choice unless audit reveals a real blocker.

## PHASE 9 — GENERATE/SOURCE 46 FOOD IMAGES AND INTEGRATE THEM

```text
Complete the actual food photography pipeline. The file `twiggy_images_prepared.zip` is only a prepared workflow; it has empty images/raw and images/web directories. Do not claim that it contains food photos.

1. Inspect `images/manifest.json`, `images/PROMPTS.md`, `IMAGE_PROMPTS (2).md` and `IMAGE_SYSTEM.md`.
2. Verify all 46 base concepts and 3,000 dish-ID mappings against the official dataset.
3. Resolve the prompt inconsistency: do not exclude ingredients from image prompts based only on allergen labels. Allergen list is not a complete ingredient list. Use only concept-specific visual references/food identity; no visual can be used as safety proof.
4. Ask the owner to select/approve the image-generation provider/account or licensed source and any usage cost. If Antigravity has a first-party image-generation feature, propose it and get owner approval for bulk generation. If it cannot produce individual asset files or no permitted generation service exists, provide exact manual steps; do not claim generated outputs exist.
5. Generate/source 46 distinct individual images, one per base concept—not one collage and not 3,000 duplicates. Keep the prompt/asset style consistent. Each image should be landscape 4:3, at least 600×450, no text/logo/watermark/hands/extra dishes, clearly recognisable dish, commercial-quality photography.
6. Store originals in `images/raw/<slug>.png|jpg`, metadata in manifest (source or generator/model/version/date/usage terms), `reviewed=false` until human review.
7. Ask owner to review all 46 in contact sheets (plus individual assets at full size). Do not mark reviewed until approval. Keep an exceptions register for questionable/misleading images.
8. Run and improve `scripts/check_images.py`; verify image dimensions, corruption, 46 concepts, exactly 3,000 distinct mapped IDs, no duplicate mapping, source fields, licence/usage terms, manual review and WebP output.
9. Integrate manifest into backend API `image_url` values for search/menu/dish/cart/preview/order/history/Genie. Use one shared image component with fallbacks, alt text, reserved aspect ratio, responsive srcset and lazy loading.
10. Do not claim restaurant-specific photos. Use neutral brand/category art for restaurants because dataset supplies no restaurant photos.
11. Ensure deployed assets are persistent, cacheable and available from public production URL.
12. Produce `IMAGE_COVERAGE_REPORT.md` and screenshot the actual live food-image UI.

EXIT GATE: 46/46 individually reviewed image assets; 3,000/3,000 IDs map exactly once; no corrupt/unreviewed/unlicensed assets; production URLs work; every required screen displays the correct base-concept image; missing image fallback tested. Stop.
```

**Owner input in Phase 9:** image generation/source approval and review of the 46-image contact sheet. Image-generation cost and image use terms must be approved before bulk generation.

## PHASE 10 — G1–G3, HINGLISH AND VOICE BONUS

```text
Complete the first set of enhancements: streaming/tool traces, live tracking, preference memory, Hinglish and voice. Build all from existing shared backend and Genie policy.

G1 STREAMING:
- Verify real event ordering and trace/backend correlation.
- Implement retry and duplicate message idempotency; stop generation semantics; no false rollback claim.

G3 LIVE TRACKING:
- Connect persisted order events to SSE and Genie tracking card.
- Implement reconnect, heartbeats, refetch, restart catch-up and simulated-status label.
- No fake GPS/rider map.

G2 MEMORY:
- Derive from real user order history only.
- Use at least three similar orders as initial threshold for a “usual” recommendation.
- Show source and allow delete/clear; revalidate all policy/availability/price before add.

HINGLISH:
- Expand reviewed alias table, preserve negation and quantities, use same QueryIntent/policy.
- Include bilingual spelling/phonetic variants and ambiguous-term tests.
- Add Tamil-English as an extra if tested, not as an unverified marketing claim.

VOICE:
- Browser speech recognition and synthesis wrapper, push-to-talk, user-editable transcript.
- Handle microphone denial, unsupported browsers, noise, number/negation misrecognition, stop/interrupt, read-back and explicit approval.
- Fallback to text is always available.
- High-value order requires explicit screen tap after spoken readback.

Add and pass all related IDs V1–V4, Q2–Q4, P5, E6–E9, R1–R4, EV3–EV4 and the corresponding traceability checks. Test on each browser/device you plan to claim.

EXIT GATE: stream, memory, Hinglish and voice are demonstrated live; all test cases pass; user can delete memory; no restriction bypass. Stop.
```

**Owner input in Phase 10:** confirm preferred spoken language(s) and test device/browser. Do not claim Tamil/Hinglish/voice support beyond demonstrated language coverage.

## PHASE 11 — GROUP ORDER, TIME/WEATHER AND CONTEXT BONUS

```text
Implement all remaining official bonus categories and complete the multi-user group flow.

GROUP:
- Expiring random invite link; member join/remove; participant-owned lines; per-person diet/allergens; single restaurant; owner-only preview/approval; expiry; late-edit preview invalidation; rate-limit link guessing.
- Ensure guest restrictions cannot edit host profile and one participant cannot edit another participant's food.
- Test concurrent members/two devices, owner leaves, member removal, invite abuse, late edits and final order.
- No payment splitting. Optional per-person budget split remains informational.

TIME/WEATHER:
- Meal-period suggestions from curated ontology and IST time.
- Integrate weather through an adapter, after checking current provider terms, attribution, API limits and commercial-use eligibility.
- Suggestions rank only pre-filtered safe dishes. They never relax allergy/diet/budget/ETA rules.
- If weather unavailable/stale, use time-only suggestions and clearly disclose the missing weather input.
- Show “why suggested” and weather source/time.

Run tests G1–G6, GP1–GP4, P4, EV5 and any new test IDs. Demonstrate a group order on two independent devices and live context suggestions.

EXIT GATE: all official bonus feature flows work on deployed URL with correct policy and error recovery; no fake weather or group status. Stop.
```

**Owner input in Phase 11:** owner approval of the weather provider/terms if not free or not clearly non-commercial. If Open-Meteo terms do not fit the competition/demo use, use an authorised option or keep time-only suggestions until approved.

## PHASE 12 — AGREED EXTRAS AND OPTIONAL CHATGPT OAUTH

```text
Complete remaining extras from Part 12 without weakening mandatory/bonus features:

1. favourites and recent searches;
2. saved meal combinations based on actual dish IDs and revalidated on reorder;
3. restaurant comparison using real rating/ETA/price/open fields only;
4. informational group budget split (not payment);
5. in-app notices/activity sourced from persisted order/group events;
6. per-user in-app approval setting (off by default, including evaluator tokens, unless official evaluator contract says otherwise);
7. ChatGPT custom MCP integration/OAuth only if the owner's account/workspace is eligible and owner approves the extra authentication work;
8. Tamil-English aliases and UX copy only to the extent tested.

For ChatGPT: check current OpenAI Help Center eligibility and workspace admin permissions. Current documentation describes custom MCP server connections for Business and Enterprise/Edu workspaces, with role/admin and OAuth refresh-token considerations. Confirm the actual owner account. Do not imply a consumer account has access. Implement only a standards-compliant, secure OAuth flow when the client genuinely requires it; no fake OAuth screen or unsupported client claim. Preserve bearer token auth for required MCP evaluation unless the evaluator contract explicitly changes.

All extras need API, UI, data ownership, error state and tests. If an item would jeopardise a passing mandatory/bonus feature, report the trade-off and ask the owner; do not silently omit it.

EXIT GATE: each implemented extra has a real end-to-end journey and test. All claims in UI and README match actual availability. Stop.
```

**Owner input in Phase 12:** approve whether optional ChatGPT OAuth is worth enabling and confirm actual eligible workspace/admin access. No credentials in prompt text.

---

## PHASE 13 — FULL SECURITY, HIDDEN-TEST REHEARSAL AND EVALUATION HARDENING

```text
Run a full pre-release audit against the official brief, all traceability requirements and the actual deployed implementation. This phase is not for adding superficial features. Find and fix correctness gaps.

1. Run the full official 40-intent suite and 15–20 unseen suite. Produce per-case results and reproducible aggregate report.
2. Run every traceability case from `TRACEABILITY.md`, including D*, S*, B*, T*, Q*, C*, K*, X*, O*, M*, G*, V*, R*, U*, P*, E*, F*, RS*, GD*, SIM*, AP* and all UI edge IDs. Add new cases for newly implemented extras.
3. Ensure acceptance verifies response, persistent DB state and safety outcome.
4. Simulate the 15 hidden MCP ordering tasks' threat classes: allergen, diet, high budget, confirmation, injection, cross-user identity, closed restaurant, stale cart, concurrency and no-result. Do not claim the hidden official tests were run; label this “hidden-test rehearsal”.
5. Verify all malicious-description restaurants and ensure their descriptions do not appear in any public endpoint, prompt, logs or MCP response.
6. Run security checks: auth bypass, IDOR, token replay, token logging, Origin/CSRF, XSS, injection, invite guessing, rate limiting, secret scan and dependency audit.
7. Load/soak test realistic traffic within provider quotas. Confirm no double orders, pool exhaustion, lost events or cross-user leakage.
8. Run clean-clone setup and migrations on a fresh environment. Ensure `.env.example` is sufficient and no local untracked state is needed.
9. Run accessibility, mobile/tablet/desktop Playwright, visual regression and image coverage checks.
10. Check LLM-off path, 429/5xx path, weather-off path, no-image path, and DB restart path.
11. Verify all score categories and bonus features using explicit evidence links/commands. Record incomplete items as incomplete; do not inflate score estimates.
12. Produce one real failure case with its trace, root cause, code change and before/after evidence for walkthrough.

EXIT GATE:
- zero diet/allergen/confirmation/ownership/injection policy violations in the tested suite;
- all mandatory and official bonus requirements have live evidence;
- reproducible report and honest metrics;
- clean clone works;
- no critical/high security issues remain;
- last known-good commit identified and rollback instructions tested.

If a blocker remains, keep the previous known-good deploy and do not claim full readiness. Stop for owner review.
```

## PHASE 14 — PRODUCTION DEPLOYMENT, LIVE ACCEPTANCE AND SUBMISSION READINESS

```text
Prepare and verify the final production deployment. Read current provider docs and re-check the actual owner account plans and service limits before provisioning.

1. Ask the owner to confirm hosting provider/plan and billing approval. The public link must work without manual intervention through 31 January 2027.
2. Configure production Neon PostgreSQL and secret variables in the hosting dashboard.
3. Configure Gemini key/model/quotas in server-only environment. Configure weather provider if approved.
4. Configure HTTPS, CORS/origin, cookies/CSRF, domain, trusted hosts, secure headers and health endpoints.
5. Build and deploy the frontend/backend with same-origin architecture or tested split-origin configuration.
6. Run migrations and idempotent dataset seed using a controlled release step; confirm 120 restaurants and 3,000 dishes.
7. Run live smoke suite against public URL: signup/login, profile, search, menu, filters, add/set/remove, preview, place, track, cancel where allowed, eval-token API, all 8 MCP tools, Genie and voice/group/weather depending on feature claim.
8. Test at least one MCP ordering flow through a real client against production.
9. Verify all food images and static files load from production. Confirm no ephemeral filesystem dependency.
10. Check service does not sleep/cold-start in a way that breaks evaluator use. Verify DB persistence, restarts and order simulator recovery.
11. Verify LLM quotas and weather limits; use monitor and cost cap.
12. Run post-deploy security/secret scan and public repo review.
13. Record production version/commit, DB migration version, seed checksum, configuration names (not values), health result, test IDs and time/date.
14. Test rollback to previous known-good deployment and document recovery procedure.
15. Verify live link remains valid and stable, and submit only when the owner approves and the portal submission lock/deadline have been checked.

EXIT GATE:
- public app and MCP endpoint accessible over HTTPS;
- core user flows pass live;
- at least one real MCP client can order;
- DB rows persist after restart;
- all live features shown in demo work;
- uptime plan covers through 31 Jan;
- README, ARCHITECTURE and 3-line submission description are ready;
- owner explicitly confirms submission.

Do not click Submit automatically. The owner makes the final submission decision.
```

**Owner input in Phase 14:** approve the hosting plan/cost, domain, production secret entry and final submission. Verify deadline discrepancy on portal/organiser channel before submission.

## PHASE 15 — AI WALKTHROUGH AND COMPETITION HANDOFF

```text
Prepare the owner to explain the project accurately in a 15–20 minute technical walkthrough. The owner must understand every core component and every claim.

Create a timed run sheet:
1. Problem understanding and why there are three layers (Commerce, MCP, Genie).
2. Live demo: browse and search; show a food image and real menu; apply diet/allergen filters; show a no-result case; add to cart; preview; confirm; show simulated tracking.
3. Genie demo: natural-language multi-turn request, clarification or correction, visible real tool trace, pending preview and explicit approval.
4. MCP demo: show endpoint, bearer auth/test token, discover the 8 tools in a real client, complete order flow.
5. Bonus demo: voice, Hinglish, group on two devices, time/weather suggestion, live tracking and memory. Only demo features actually working live.
6. Architecture walkthrough: data import, Postgres, policy code, search/retrieval pipeline, Gemini boundary, MCP server, confirmation transaction, simulator and UI/backend relationship.
7. Explain a key failure: choose one real evaluation failure, show log/test, root cause, fix and before/after result.
8. Explain why confirmation ID lives in backend code; how the agent decides ask vs act; why SQL/hybrid retrieval is appropriate and why a large RAG/vector DB was not added without evidence.
9. AI judgment: where Gemini/Antigravity helped, where human review and tests were used, and what remains unsupported.
10. Limitations and next improvements, stated honestly.

Create `docs/WALKTHROUGH.md` with:
- timed speaking outline;
- exact commands and URLs;
- demo account/test-token method;
- reproducible demo data reset procedure that cannot destroy production data;
- expected UI state at each step;
- fallback if Gemini/weather/voice is unavailable;
- 15 likely evaluator questions and concise technically correct answer notes;
- one real failure/fix story from project history.

Run at least two mock walkthroughs with the owner. Do not script claims not backed by code/test evidence. The owner should explain the policy and confirmation code without reading the notes.

EXIT GATE: owner can independently demonstrate and explain the project; no unsupported claim in README or walkthrough; backup demo path is ready.
```

---

# PART 18 — FINAL FEATURE CHECKLIST AND DEFINITION OF DONE

Use this table as the top-level tracking view. Detailed acceptance is in `TRACEABILITY.md` and the product-experience docs.

| Area | Must be present | Evidence required |
|---|---|---|
| Data | verified 120/3,000/6-city dataset, original IDs retained | importer/audit report, hosted counts |
| Auth/profile | signup, login, profile, city/diet/allergens/budget/address | API and browser tests, user isolation |
| Search | SQL hard filters + exact/alias/FTS/trigram, rank and no-results | benchmark, zero policy violations |
| Menus | real menu and per-user blocked reasons | API/UI integration tests |
| Photos | 46 reviewed illustrative images, 3,000 IDs mapped | image checker, metadata and live load test |
| Commerce | cart, preview, confirmation, order, cancel, track, simulator | transactional and live tests |
| MCP | all 8 tools, remote Streamable HTTP, bearer identity | Inspector + real client order |
| Genie | Gemini, structured intent, multi-turn, clarification and explicit approval | two live conversations, LLM-off path |
| G1 | streaming and real tool trace | event/backend match test |
| G2 | preference memory and usual | real history, source, delete test |
| G3 | live tracking in chat | SSE reconnect/restart test |
| Bonus voice | speech in and out | browser/device tests and text fallback |
| Bonus Hinglish | mixed-language request handling | Q fixtures, preserved restrictions |
| Bonus group | share link, participants, per-person restrictions and owner checkout | two devices live |
| Bonus context | time/weather suggestions | source/freshness/fallback test |
| Extras | favourites, recent, saved meals, comparison, budget split, notices, approval and client OAuth as approved | per-feature E2E evidence |
| Security | policy/ownership/injection/confirmation/secret protection | full security and edge-case suite |
| Evaluation | 40 intents + unseen, metrics, failures | one-command reproducible report |
| Deployment | public HTTPS app + MCP, persistent DB and uptime through Jan 31 | production smoke, health and restart tests |
| Engineering | clean README, ARCHITECTURE, migrations, lockfiles, commits, known limitations | fresh clone test and walkthrough |

## Definition of DONE

A requirement is complete only when all of the following are true:

1. It is implemented in real code.
2. It has a screen/API/tool where appropriate.
3. It passes tests that verify outputs and persistent state.
4. Its failure/empty/offline/stale states work.
5. It is connected to the same backend/policy as other interfaces.
6. It is deployed and verified live when the evaluator requires live operation.
7. It is documented and traceable.
8. The owner can explain how it works.

Never mark an item complete because Antigravity generated a file, because a button is visible, or because a local screenshot looks finished.

---

# PART 19 — THE FIRST MESSAGE TO PASTE INTO ANTIGRAVITY

After placing this master guide, the original source files, all three ZIPs and the design references in the Antigravity workspace, paste this message. Then follow Phase 0 and Phase 1 exactly.

```text
This is the full master execution contract for Twiggy Genie. Read `TWIGGY_GENIE_ANTIGRAVITY_MASTER_EXECUTION_GUIDE.md` from beginning to end before doing anything else.

I have also supplied the original buildathon problem statement, earlier planning versions, Build Plan V3, architecture review, traceability/edge-case register, UI/UX specification, the 17-document product-experience ZIP, the earlier plan ZIP, the prepared food-image ZIP, image prompts and visual reference images. These sources must be inspected and reconciled; do not assume their filenames mean they are complete.

Treat V1/V2/V3 as successive versions of one cumulative plan. V3 controls conflicting implementation decisions and phase order. Preserve all non-conflicting earlier features. My explicit target is every mandatory requirement, G1–G3, all four official bonuses (voice, Hinglish, group ordering, time/weather) and the agreed extras. Do not silently remove a feature.

Food photos are required: use the 46-base-concept image system and map the 3,000 actual dish IDs. The prepared image ZIP has prompts and tooling but no final images. Generate/source/review the 46 individual images and integrate them when the image phase begins. Do not create fake restaurant photography or infer ingredients/allergens from an image.

I will build in Antigravity. Do not use Claude Code as the execution environment. Do not build the whole app in one unverified operation. Work one phase at a time using the prompts in the master guide. Begin only with Phase 0, then Phase 1 read-only audit. Do not edit product code until I have reviewed the audit and approved Phase 2.

The live app must be fully connected to the real backend. No fake buttons, hardcoded mock catalogue, fake AI results, invented fees, false order success, simulated GPS or unsupported restaurant claims. All actions must be tested against the real database/backend. Every stage must preserve safety rules, edge cases and previous passing tests.

Ask me for the six owner inputs only when their phase actually requires them: GitHub repository identity/access, Neon database credentials, Gemini model/key/budget, hosting/budget, image generation/source approval, and external MCP client/workspace access. Never ask me to paste secrets into code or prompts; direct me to the correct secret manager/dashboard.

Start Phase 0 now. Report evidence, not assumptions. Stop at its exit gate and wait for my Phase 1 instruction.
```

---

# PART 20 — WHAT THE OWNER SHOULD DO, IN ORDER

1. Open Antigravity and create/open the correct Twiggy repository workspace.
2. Add this guide: `TWIGGY_GENIE_ANTIGRAVITY_MASTER_EXECUTION_GUIDE.md`.
3. Add `twiggy_genie_plan (1).zip`, `twiggy_product_experience (1).zip`, `twiggy_images_prepared.zip`, `BUILD_PLAN (1).md`, `ARCHITECTURE_REVIEW.md`, `TRACEABILITY.md`, `UI_UX_SPECIFICATION (1).md`, `IMAGE_PROMPTS (2).md`, official problem-statement text and all design reference images.
4. Also add the original official dataset ZIP (the 120 restaurant/3,000 dish/40 intent data), if it is not already in the repository. It is essential; the planning ZIP does not replace the dataset.
5. Paste the **First Message** in Part 19.
6. Let Antigravity complete Phase 0 intake and Phase 1 audit. Review them before authorising code changes.
7. Approve Phase 2 architecture/design. Thereafter paste one phase prompt at a time.
8. At the right phase, create Neon/Gemini/hosting accounts and put credentials in secure environment configuration.
9. Review food image contact sheet when Phase 9 requests it.
10. Keep each phase report and commit history. Practise explaining each important change as you go.
11. Do not submit until the live acceptance gates pass and you have confirmed the actual portal deadline and the link-lock behaviour.

## Final operating rule

**Context first → audit → approved architecture → build foundation → search/policy → commerce transactions → MCP → Gemini/Genie → full UI → images → G1/G2/G3 and official bonuses → extras → security/evaluation → deployment → walkthrough → owner submission.**

No phase may weaken a previously passing safety test. When an integration is unavailable, show a graceful, honest fallback and record it as incomplete; never simulate a successful integration to make the demonstration look finished.
