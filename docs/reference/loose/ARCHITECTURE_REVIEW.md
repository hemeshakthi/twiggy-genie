# Final architecture review (for approval). No product code yet.

## 1. Search: what I recommend
Accept the layered hybrid. My earlier "fuzzy + alias table" under-specified it. One change to your proposal: **filter inside SQL, not after retrieval**, and add a channel that suits a 46-dish catalogue better than embeddings.

```
message
 -> A. guard: deterministic diet/allergy/negation detector (works without the LLM)
 -> B. LLM -> QueryIntent (strict schema; concept IDs only from the known list)
 -> C. merge with conversation state (restrictions only ever add)
 -> D. concept retrieval over 46 base dishes: exact | alias | trigram | full text
                                          | LLM concept selection | [embeddings if proven]
 -> E. Reciprocal Rank Fusion (k=60); an exact name match goes first
 -> F. SQL: concept IDs AND diet AND allergens AND price AND open AND city, then ETA
 -> G. rank, collapse size variants, diversify by restaurant
 -> H. revalidate, explain from real fields, or fall back / ask
```

**LLM concept selection.** The whole vocabulary (46 names plus tags) fits in one prompt. The model picks matching IDs for "something like butter chicken but vegetarian" from a closed list, in the same call as B. It cannot invent a dish, needs no index, and SQL still removes anything disallowed. Its judgement of similarity is model opinion, so say "you might like", not "tastes like".

**QueryIntent**: actions[] (several per message), dish/concept IDs, restaurant, cuisine, category, meal, quantity, party_size, people[] with own restrictions, diet, exclude_allergens, exclude_concepts, price limit + scope (item/order/per person), max ETA, spice range, location, soft preferences, refers_to, ambiguities[]. Invalid output: one repair retry, then rules-only parsing and a question.

**Ontology** (`food_ontology.yaml`, versioned): per concept: id, aliases with language, category, meals, tags, and `source` = dataset_name or curator. Curator tags (light, filling) are shown as our classification, never as catalogue fact. A test fails if any of the 46 is missing or an alias maps twice.

**Ranking** (configurable): match grade, soft preferences, rating, ETA, price, past orders. Unknown properties score zero.

**Fallback**: exact -> alias -> fuzzy/text -> concept selection -> same category -> ask. Say which step was used. Only soft preferences relax, and only aloud.

**Model choices** (to confirm by measurement, not decided): a tool-calling LLM with a free or cheap tier as primary and a second provider as fallback; for benchmark E either a hosted embedding API or multilingual-e5-small in memory. 46 vectors never need a vector database.

## 2. Benchmark
| Run | Channels |
|---|---|
| A | SQL exact |
| B | A + aliases |
| C | B + full text + trigram |
| D | C + LLM concept selection, fused |
| E | D + embeddings |
| F | E + reranker (only if E beats D) |

- About 120 labelled queries across: exact, typo, synonym, regional, transliteration, Hinglish, Tamil-English, semantic, negation, contradiction, correction, budget, group, no-answer.
- Split dev/test before writing aliases. Aliases and weights are tuned on dev only, otherwise the score is fake.
- Relevance graded 0-2 per concept. Recall@5/10, Precision@5, MRR, NDCG@5, exact accuracy, empty-result correctness, violations, p50/p95, tokens and cost.
- With 46 concepts Recall@10 is nearly saturated; decide on Recall@5, MRR and empty correctness.
- Adopt embeddings only if test Recall@5 improves by 5 points or more, violations stay 0 and p95 grows under 300 ms. Publish the losing result too.
- F is conditional because a reranker has only short names to read. This narrows your request; say if you want F run regardless.
- Nothing has been benchmarked yet.

"As good as Swiggy": their ranking learns from real user behaviour, which we do not have. What we can aim to do well, and prove, is correctness on this catalogue.

## 3. Corrections to my earlier architecture
| # | Problem | Change |
|---|---|---|
| 1 | A restriction said in chat ("I'm allergic to soy") depended on the LLM and MCP tools only knew the profile | Guard A + optional `exclude_allergens` / `diet` on search, add_to_cart, preview; stored on the cart line; can only tighten; rechecked at place |
| 2 | Cart could change between version check and order insert | place_order and every cart write lock the cart row first |
| 3 | Price or availability change does not bump cart version | Confirmation stores a hash of items, prices, availability, address; recompute at place |
| 4 | Several live confirmations possible | New preview revokes older ones; successful order clears the cart in the same transaction |
| 5 | Browser EventSource cannot send a bearer header | Cookie session or fetch streaming; never a token in the URL |
| 6 | Simulator could double-write events | Conditional update `WHERE status = expected`, unique(order_id, status), and catch-up on every track read |
| 7 | Public link can drain the LLM quota before 31 Jan | Per-user rate limit and daily cap |
| 8 | The data has no per-dish availability | Add `is_available` (default true) with an admin/test toggle; disclose that it is ours |

## 4. Can one FastAPI service carry it?
Yes at demo scale, if: one instance and one worker; all database and LLM calls async (password hashing in a thread pool); SSE streams do not hold a database connection, send heartbeats and resend current state on reconnect; MCP runs stateless (verify the mount and SDK lifespan in gate 2, with Inspector); tracking polls the database rather than LISTEN/NOTIFY, which transaction poolers do not support.

**Hosting risk:** Render's free web service sleeps after 15 idle minutes and takes about a minute to wake, and its free Postgres expires after 30 days ([Render](https://render.com/articles/platforms-with-a-real-free-tier-for-developers-in-2026)). A database created now would expire before 31 Jan. Recommendation: a paid always-on instance until 31 Jan, and a database without that expiry (Neon is one candidate; check its current limits).

## 5. Order confirmation and external clients
Protocol: random ID bound to user, cart version and snapshot hash; short expiry; single use; consumed under cart lock in one transaction; policy re-run; retries return the existing order_id.

| Threat | Result |
|---|---|
| Stolen ID used by another user | Fails: bound to token's user |
| Replay, double click, lost response | One order |
| Cart or price changed | CONFIRMATION_STALE |
| Injected text says "pre-approved" | Descriptions never leave the server |
| External model calls preview then place without asking the human | **Not preventable by the server** |
| External model fills `acknowledge` itself | **Also not preventable**: it is a speed bump, not proof |

Offer a per-user setting "require approval in the Twiggy app" (off by default so hidden tests can place orders): place_order then returns APPROVAL_REQUIRED until the user taps Approve on our site. That is real human proof. Do not rely on MCP elicitation, client support varies.

ChatGPT needs OAuth (reported, test it); Claude accepts request headers; Cursor and Inspector accept bearer tokens.

## 6. What cannot be supported honestly
| Request | Why | What Genie says or does |
|---|---|---|
| "no onion", "without ghee", any ingredient | No ingredient field | Can't verify; offer Jain-friendly filter or declared allergens |
| Calories, protein, healthy, not oily | No nutrition data | Can't verify; "Healthy" is only a restaurant cuisine label |
| "enough for 3" | No portion size | Ask how many plates |
| Cross-contact safety | Not in data | Warn on every allergy preview |
| Popular, bestseller, reviews | No such data | Use rating only |
| Dish photos, add-ons, customisation | Not in data | Not shown |
| Delivery fees, coupons, payment | Not in brief or data | Not charged, not claimed |
| Real riders, live traffic, restaurant acceptance | No integration | Labelled simulation |
| Real street distance, saved addresses | Only restaurant coordinates | User sets location; else city centre, disclosed |
| "soup for rain" | No soup among the dishes | Suggest only existing dishes |

## 7. Definition of DONE
Every gate: its tests in TRACEABILITY.md pass in CI, no earlier test breaks, committed, you can explain it aloud, and "live" items are checked on the public URL.

| Gate | Also required |
|---|---|
| 1 Foundation | Seed counts 120/3000 on the hosted database; migration runs from empty; eval token works live |
| 2 Orders + MCP | Inspector and one real assistant order on the live URL; order survives a restart |
| 3 Security | Every S, X, K and M test for gates 1 to 3 passes against live; zero violations |
| 4 Genie | Two full conversations with edits on a phone and a desktop; LLM-off test passes |
| 5 Evals | One command reproduces the report; 40 intents + unseen; search benchmark table committed |
| 6 Memory, Hinglish, voice | Each demoed live; voice tried on each browser claimed |
| 7 Context, group | Two devices complete a group order live |
| 8 OAuth | A real ChatGPT order; otherwise documented as not supported |

## 8. Approval needed
This should be the last planning round: the rules text says 26 Dec. Gate 1 does not depend on the benchmark, so approving lets it start now.
