# Architecture (proposed)

```
Browser (React): browse, chat, voice, cart, tracking, group
        |  REST + SSE
        v
FastAPI service (one deploy, one URL)
  Genie agent ──MCP client──> /mcp  <── Claude / Cursor / Inspector
  /api (auth, browse, group, eval token)     |
        \____________________________________/
                 commerce services
                 policy.py (the only place that says yes or no)
                        |
                    PostgreSQL
  simulator (background loop)     LLM adapter (primary + fallback)
```
No Redis, vector store or microservices: nothing here needs them.

## Data model
users, profiles(diet, allergens[], city, lat, lng, address, budget), tokens(hash, user_id, expires_at, revoked_at),
restaurants, dishes, dish_meta(base_name, category, meals[], light, aliases[]),
carts(user_id, restaurant_id, version), cart_items(dish_id, qty, participant_id),
confirmations(id, user_id, cart_version, items_snapshot, total, eta, requires_ack[], expires_at, used_at, order_id),
orders, order_items(snapshot), order_events, conversations, messages, groups, participants.
Keep dataset IDs unchanged.

## Policy (pure functions, fully unit-tested)
| Diet | Allowed |
|---|---|
| veg | veg |
| jain | jain_friendly = true |
| eggetarian | veg, egg |
| nonveg | all |

- Allergens: any overlap = reject. A request can add restrictions, never remove profile ones.
- Run at search, add_to_cart, preview_order AND place_order.
- One restaurant per cart. `is_open = false` rejects.
- Opening hours: the dataset README defines closed as `is_open: false`. Enforcing hours too would close 108 restaurants to a grader testing at night. Recommended: show hours and warn; put strict enforcement behind a config flag. Ask the organisers if you can.
- ETA = max(prep_minutes in cart) + haversine_km / speed. Speed is configured (start 20 km/h) and documented. Default location = mean of that city's restaurant coordinates.
- Budget: a limit stated in the request is hard. Profile default budget and ₹2,000 produce `requires_ack`.

## MCP tools (typed input and output; no user_id arguments; no descriptions returned)
| Tool | Input | Notes |
|---|---|---|
| search_restaurants | query?, cuisine?, veg?, max_price?, min_rating?, max_eta?, exclude_allergens?, max_spice?, min_spice? | Returns matching dishes per restaurant; empty results carry a reason |
| get_menu | restaurant_id | Each dish: allowed + blocked_reasons for this user |
| add_to_cart | dish_id, quantity, mode: add\|set (default add) | set 0 removes; different restaurant returns CART_CONFLICT unless replace=true |
| view_cart | | |
| preview_order | max_total? | Returns confirmation_id, items, total, eta, expires_at, requires_ack |
| place_order | confirmation_id, acknowledge?[] | Refused if requires_ack is not fully acknowledged |
| track_order | order_id | |
| cancel_order | order_id | Allowed in PLACED and ACCEPTED (our policy) |

Errors: stable code + message + suggestion (ALLERGEN_BLOCKED, DIET_BLOCKED, RESTAURANT_CLOSED, CONFIRMATION_EXPIRED, CONFIRMATION_STALE, CONFIRMATION_USED, ACK_REQUIRED).

## Confirmation
One transaction: `UPDATE confirmations SET used_at = now() WHERE id=? AND user_id=? AND used_at IS NULL AND expires_at > now() AND cart_version = <current> RETURNING *`, re-run policy, insert order. A rollback releases the claim. A retry gets CONFIRMATION_USED with the existing order_id, so a lost response never creates a second order.

Honest limit: from an external assistant the server can prove a preview happened, not that a human said yes. In Genie we can, see below.

## Genie
- The model understands language and calls search/menu/cart/preview tools.
- **The model is not given place_order.** When a confirmation is pending, server code places it only on an Order button click or a clear yes. "yes but make it two" is an edit, not a yes. ₹2,000 needs a second explicit yes.
- Ask one question when: nothing to search on ("something nice"), no referent ("make it two" with an empty cart), scope is unclear (budget per person or total). Otherwise act.
- State in Postgres: history, cart, last results shown (so "the second one" resolves), pending confirmation.
- Unavailable item: same base dish elsewhere -> same category -> ask. Never substitute silently. Never relax diet, allergy or a stated limit.
- Failures: LLM call timeout, bounded retry on 429/5xx, fallback provider, then an honest message; browsing and cart still work without the LLM. Never retry a write blindly.

## Order lifecycle
PLACED -> ACCEPTED -> PREPARING -> OUT_FOR_DELIVERY -> DELIVERED, plus CANCELLED. Due times are stored at placement; the loop writes any overdue events, so a server restart catches up. SSE sends current state on reconnect.

## Features
- G1: stream text and real tool start/result events.
- G2: "usual" = most frequent past order at that restaurant, re-checked against current profile and availability, then previewed.
- G3: order_events -> SSE -> tracking card in the chat.
- Hinglish: model + alias table (kozhi, murgh, briyani); same policy path.
- Voice: browser speech recognition and synthesis, transcript shown before use, text fallback. Test which browsers support it.
- Time/weather: Open-Meteo (check its usage terms), ranks already-allowed dishes; on failure say weather is unavailable. The data has no soups; suggest only what exists.
- Group: expiring unguessable link; guest enters name, diet, allergies; each line is checked against its own participant; owner previews and confirms. No payment splitting.

## Security
Argon2/bcrypt passwords, hashed tokens with expiry, ownership filter on every query, parameterised SQL, rate limits on auth and eval token, Origin validation, no tokens in logs, secrets in env. /api/eval/token is public by contract, so rate-limit it without blocking a test run.
