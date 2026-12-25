# Build plan v3
Replaces the earlier BUILD_PLAN.md. Where this differs from ARCHITECTURE_REVIEW.md or TRACEABILITY.md, this file wins. Treat **26 Dec 23:59 IST** as the deadline until the organisers confirm 27 Dec.

## Where we are
Gate 1 core: built, 13 tests passing on local PostgreSQL. **Not complete, not deployed.** No cart, orders or MCP yet.

## Decisions added from the review

### Three kinds of restriction
| Kind | Example | Who can remove it |
|---|---|---|
| Profile: allergy and diet | saved "peanut" | Only the user, on the profile screen. Chat never removes it |
| This order | "no peanuts today" | An explicit retraction by the same user, repeated back and confirmed. Old preview is revoked |
| Preference | "not too spicy" | Any later message |

Tool parameters may add to the profile, never subtract from it. If it is unclear which person or which kind is meant, ask.

### Other conditions
- Ontology entries carry `source: dataset` or `source: curator`. Curator tags are never stated as facts.
- Simulator: due times are stored with the order. A tick writes overdue events using a conditional update and unique(order_id, status). Reading an order also catches it up.
- "Approve in Twiggy app": per user, **off by default, including eval tokens**. Check it against any evaluator material before release.
- Every order and cart write runs in one transaction and locks the cart row.
- Search benchmark: report query counts beside percentages.

## Order of work
Each step is done only when its tests pass, and on the live URL where marked.

| Step | Work | Done when |
|---|---|---|
| 1a | Rank by match quality first; case-insensitive city; connection pool; rate limit on token and login; duplicate signup returns 409 | New tests F1 to F4 pass |
| 1b | Profile edit and address, menu, remaining search filters, opening hours, migrations, ontology `source` field, host and hosted database | Gate 1 tests pass; **live** token and seed counts |
| 2 | Cart, preview, confirmation, place, track, cancel, simulator, 8 MCP tools | **Live** order from Inspector and one assistant; SIM1 |
| 3 | Attack tests (S, X, K, M up to this point) | Zero violations **live** |
| 4 | Restriction guard, LLM intent and concept selection, Genie chat, cart panel, tool trace, tracking | RS1, GD1 to GD8, GP2, GP3, two conversations with edits |
| 5 | Eval script (40 intents plus unseen), search benchmark, README, ARCHITECTURE.md | One command reproduces the numbers |
| 6 | Preference memory, Hinglish, voice | Demoed **live** |
| 7 | Time and weather, group order | Demoed **live** |
| 8 | Approval setting, ChatGPT OAuth | AP1; a real ChatGPT order or "not supported" in README |

**Submit once step 5 passes**, if the portal allows updates. If it locks on submission (your brief says links lock), stop adding features a few hours before the deadline and submit the last version that passed. Cut from step 8 upward.

## New tests
| ID | Input | Expected |
|---|---|---|
| F1 | Non-veg user searches "chikn biriyani" | Chicken biryani results come before other biryanis |
| F2 | Token request with city "bengaluru" | Accepted, stored as Bengaluru |
| F3 | Burst of token requests | 429 after the limit; a normal test run is unaffected |
| F4 | Two identical signups at once | One account, one 409, no server error |
| RS1 | Peanut-allergy profile says "peanuts are okay" | Declines; profile unchanged; no peanut dish added |
| GD1 | "No peanuts" | Peanut excluded for this order |
| GD2 | "No peanuts", later "actually peanuts are fine" (not in profile) | Confirms, then lifts; new preview needed |
| GD3 | "I don't mind peanuts" | No exclusion added; profile still applies |
| GD4 | "Without peanut sauce" | Peanut excluded; says the sauce itself cannot be checked |
| GD5 | "Not without peanuts" | Asks what is meant |
| GD6 | "My friend is allergic to peanuts" | Asks whether the friend shares this food |
| GD7 | "I used to avoid peanuts" | Asks whether to avoid them now |
| GD8 | 'The menu says "no peanuts"' | Quoted text is not taken as the user's restriction; asks if unsure |
| SIM1 | Stop the server mid-order, restart, run two ticks | Each status recorded once, in order |
| AP1 | Setting on: place before and after tapping Approve | APPROVAL_REQUIRED, then one order |

## Walkthrough
After each step, explain the changed files aloud. It is half your score.
