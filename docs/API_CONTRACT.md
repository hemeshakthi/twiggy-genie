# Twiggy Genie — Frozen API & MCP Contract

All REST routes live under `/api/*`, health checks at `/health/*`, and the remote Streamable HTTP MCP endpoint at `/mcp`. Both REST and MCP delegate to the exact same `services/` and `policy.py` functions.

---

## 1. Authentication Modes & Headers

1. **Web Browser Session (Same-Origin Cookie + CSRF):**
   - `POST /api/signup` and `POST /api/login` set an `HttpOnly`, `Secure` (in HTTPS), `SameSite=Lax` (or `SameSite=None; Secure` if split-origin fallback is used) session cookie (`twiggy_session`) containing an opaque random session ID stored as a SHA-256 hash in `sessions` / `api_tokens`.
   - `POST /api/signup` and `POST /api/login` also return a non-secret CSRF token (`csrf_token`) and set a readable `twiggy_csrf` cookie. Every state-changing web request (`POST`, `PATCH`, `DELETE`) using cookie auth requires matching `X-CSRF-Token` header and valid `Origin`/`Referer`.
   - Web sessions are **never** stored in `localStorage`.
2. **Bearer Token Auth (`/mcp`, `/api/eval/token`, programmatic API):**
   - `Authorization: Bearer <raw_token>` (SHA-256 hashed at rest in `api_tokens`).
   - `POST /api/eval/token` creates a fresh user + profile + bearer token and returns `{"token": "..."}`.
   - User-created personal MCP tokens (`POST /api/tokens`) show the raw token **once** and store only its hash, label, prefix, expiry, and `revoked_at`.

---

## 2. Standard Error Envelope

Every 4xx/5xx REST error and MCP tool error uses stable machine codes:

```json
{
  "error": {
    "code": "ALLERGEN_BLOCKED",
    "message": "Lemon Rice declares allergen: peanut.",
    "field": "dish_id",
    "suggestion": "Choose another dish without peanut.",
    "request_id": "req_01J...",
    "details": {}
  }
}
```

**Canonical Error Codes:**  
`AUTH_REQUIRED` (401), `TOKEN_EXPIRED` (401), `TOKEN_REVOKED` (401), `CSRF_FAILED` (403), `FORBIDDEN` (403), `ORIGIN_DENIED` (403), `NOT_FOUND` (404), `EMAIL_EXISTS` (409), `CART_CONFLICT` (409), `CONFIRMATION_STALE` (409), `CONFIRMATION_USED` (409), `CONFIRMATION_EXPIRED` (409), `ORDER_NOT_CANCELLABLE` (409), `APPROVAL_REQUIRED` (409), `ACK_REQUIRED` (422), `DIET_BLOCKED` (422), `ALLERGEN_BLOCKED` (422), `RESTAURANT_CLOSED` (422), `DISH_UNAVAILABLE` (422), `BUDGET_EXCEEDED` (422), `UNSUPPORTED_CITY` (422), `INVALID_QUANTITY` (422), `RATE_LIMITED` (429), `LLM_UNAVAILABLE` (503).

---

## 3. REST Endpoint Contracts

### Health & Ops
| Method & Path | Auth | Request | Response |
|---|---|---|---|
| `GET /health/live` | Public | - | `200 {"status": "alive"}` |
| `GET /health/ready` | Public | - | `200 {"status": "ready", "db": "ok"}` (executes `SELECT 1`, zero secrets) |

### Auth, Eval Token & Profile (`S01`, `S02`, `S12`, `S14`)
| ID | Method & Path | Auth | Request Schema | Response / Status |
|---|---|---|---|---|
| `A1` | `POST /api/signup` | Public (rate-limited) | `{email, password(min 8), diet, allergens[], city, budget(>0), address_label?, address_text?, lat?, lng?}` | `201 {user, csrf_token}` + sets session cookie (`409 EMAIL_EXISTS` on duplicate, `422 UNSUPPORTED_CITY`) |
| `A2` | `POST /api/login` | Public (rate-limited) | `{email, password}` | `200 {user, csrf_token}` + sets session cookie (`401` on invalid) |
| `A2b` | `POST /api/logout` | Cookie + CSRF | `{}` | `200 {ok: true}` + revokes session & clears cookie |
| `A0` | `POST /api/eval/token` | Public (high-ceiling rate limit) | `{diet, allergens[], city, budget}` *(exact contract, direct fields)* | `200 {"token": "..."}` (`422 UNSUPPORTED_CITY`, `429` above burst ceiling) |
| `A3` | `GET /api/me` | Session or Bearer | - | `200 {id, email, diet, allergens[], city, lat, lng, budget, default_address_id, eta_basis, require_app_approval}` |
| `A5` | `PATCH /api/me` | Session+CSRF or Bearer | `{diet?, allergens[]?, city?, budget?, default_address_id?, require_app_approval?}` | `200 {profile, preview_revoked: bool}` |
| `A6` | `GET/POST/DELETE /api/addresses[/{id}]` | Session or Bearer | `POST {label, address_text, lat?, lng?, is_default?}` | `200 {addresses[], preview_revoked?}` |
| `A19` | `GET/POST/DELETE /api/tokens[/{id}]` | Session+CSRF | `POST {label, expires_in_days?(1..90)}` | `POST 201 {id, label, prefix, expires_at, token_once}` |

### Discovery, Search & Menus (`S03`–`S06`, `S16`)
| ID | Method & Path | Auth | Query / Body | Response |
|---|---|---|---|---|
| `A7` | `GET /api/restaurants` | Session or Bearer | `?city=&cuisine=&min_rating=&max_eta=&is_open=&pure_veg=&sort=&limit=&offset=` | `200 {restaurants[], total, eta_basis}` *(never includes `description`)* |
| `A7b` | `GET /api/restaurants/compare` | Session or Bearer | `?ids=R001,R002,R003` | `200 {restaurants: [{id, name, city, cuisine, rating, eta_minutes, price_band, open_hours, is_open}]}` |
| `A4` | `GET /api/search` | Session or Bearer | `?q=&city=&cuisine=&diet=&exclude_allergens=&max_price=&min_rating=&max_eta=&min_spice=&max_spice=&open_only=&sort=&limit=` | `200 {results[], concepts_matched[], empty_reason?, relaxable_soft_filters[], eta_basis}` |
| `A8` | `GET /api/restaurants/{id}/menu` | Session or Bearer | `?q=&category=` | `200 {restaurant (no description), eta_minutes, eta_basis, hours_warning?, categories[], dishes: [{..., image_url, image_alt, allowed, blocked_reasons[]}]}` |

### Cart, Preview, Orders & Tracking (`S08`–`S11`)
| ID | Method & Path | Auth | Request Schema | Response |
|---|---|---|---|---|
| `A10` | `GET /api/cart` | Session or Bearer | - | `200 {cart_id, restaurant, version, items[], subtotal, total, item_count, budget, budget_warning, warnings[]}` |
| `A9` | `POST /api/cart/items` | Session+CSRF or Bearer | `{dish_id, quantity(>=0), mode("add"|"set"), replace(bool=false), order_exclude_allergens?[]}` | `200 {cart}` (`409 CART_CONFLICT` with current & incoming restaurant; `422 DIET_BLOCKED/ALLERGEN_BLOCKED/RESTAURANT_CLOSED/DISH_UNAVAILABLE/INVALID_QUANTITY`) |
| `A11` | `POST /api/cart/preview` | Session+CSRF or Bearer | `{max_total?, order_exclude_allergens?[]}` | `200 {confirmation_id, expires_at, cart_version, snapshot_hash, restaurant, items[], subtotal, total, eta_minutes, eta_basis, address, diet_allergen_summary, cross_contact_warning, requires_ack[], warnings[]}` |
| `A12` | `POST /api/orders` | Session+CSRF or Bearer | `{confirmation_id, acknowledge?[], idempotency_key?}` | `201/200 {order}` (`409 CONFIRMATION_STALE/EXPIRED/USED/APPROVAL_REQUIRED`, `422 ACK_REQUIRED/RESTAURANT_CLOSED/DISH_UNAVAILABLE`) |
| `A12b` | `POST /api/orders/{id}/approve` | Session+CSRF | `{}` | `200 {order}` (approves pending in-app-approval order when user enabled `require_app_approval`) |
| `A13` | `GET /api/orders` & `GET /api/orders/{id}` | Session or Bearer | - | `200` with catches up overdue simulator events before returning order + `items[]` + `events[]` + `simulated: true` |
| `A14` | `GET /api/orders/{id}/events` | Session (cookie) | - | `text/event-stream` SSE sending `state`, `event`, `heartbeat`, auto-closing cleanly when `DELIVERED`/`CANCELLED` |
| `A15` | `POST /api/orders/{id}/cancel` | Session+CSRF or Bearer | `{reason?}` | `200 {order}` if `PLACED` or `ACCEPTED`, else `409 ORDER_NOT_CANCELLABLE` |

### Genie Chat, Memory, Groups, Suggestions & Extras (`S07`, `S13`, `S15`, `S17`–`S20`)
| ID | Method & Path | Auth | Request / Body | Response |
|---|---|---|---|---|
| `A16` | `POST /api/chat` | Session+CSRF or Bearer (chat rate-limited) | `{message_id, conversation_id?, text, input_mode("text"|"voice")}` | `text/event-stream` SSE events: `message_start`, `tool_start`, `tool_result`, `cards`, `text_delta`, `clarify`, `preview`, `error`, `done` |
| `A17` | `GET/DELETE /api/chat` | Session+CSRF or Bearer | `?conversation_id=` | `GET` returns conversation history + active pending preview/clarification; `DELETE` resets chat keeping profile & cart |
| `A18` | `GET/DELETE /api/memory[/{id}]` | Session+CSRF or Bearer | - | List real learned/explicit memories + `usual` summary; delete one or all |
| `A20` | `POST /api/groups`, `POST /api/groups/join/{token}`, `GET /api/groups/{id}`, `POST /api/groups/{id}/items`, `DELETE /api/groups/{id}/members/{pid}`, `POST /api/groups/{id}/preview`, `POST /api/groups/{id}/orders` | Session+CSRF (guest token cookie/header for joined guests) | Per-participant name/diet/allergens, `dish_id`, `quantity`, `mode` | Server-enforced per-participant diet/allergen checks, informational budget split, owner-only preview & checkout |
| `A21` | `GET /api/suggestions` | Session or Bearer | `?opt_out=` | `200 {meal_period, ist_time, weather: {...}|null, weather_source?, weather_unavailable_reason?, dishes[], why}` |
| `A22` | `GET/POST/DELETE /api/favourites`, `GET/DELETE /api/recent-searches` | Session+CSRF | `{target_type("dish"|"restaurant"), target_id}` | User-scoped saved favourites & recent search history |
| `A23` | `GET/POST/DELETE /api/saved-meals`, `POST /api/saved-meals/{id}/load` | Session+CSRF | `{name, items: [{dish_id, quantity}]}` | Revalidates every line against current profile/open/price before loading cart |
| `A24` | `GET /api/notices`, `POST /api/notices/{id}/dismiss` | Session+CSRF | - | Derived from persisted order/group events |

---

## 4. MCP Server Contract (`/mcp`)

- **Transport:** Official MCP Python SDK (`mcp`) Streamable HTTP mounted at `/mcp`, configured stateless (`stateless_http=True`, `json_response=True`) for serverless compatibility.
- **Auth:** `Authorization: Bearer <token>` validated against `api_tokens` hash on every request. Missing/invalid/expired/revoked → HTTP `401` JSON-RPC/auth error. Invalid `Origin` header (when present and not allowlisted) → HTTP `403 ORIGIN_DENIED`.
- **Identity Rule:** Zero tools accept `user_id`. All ownership derives from the verified bearer token.
- **Sanitization Rule:** `restaurants.description` is **never** included in any MCP tool response.

### Exact Input / Output Contracts for the 8 Mandatory Tools

1. **`search_restaurants`**
   - *Input:* `{query?: str, city?: str, cuisine?: str, veg?: Literal["veg","jain","eggetarian","nonveg"], max_price?: int, min_rating?: float, max_eta?: int, exclude_allergens?: list[Allergen], min_spice?: int, max_spice?: int, limit?: int(1..25)}`
   - *Output:* `{restaurants: [{restaurant_id, name, city, cuisine, rating, open_hours, is_open, eta_minutes, eta_basis, matching_dishes: [{dish_id, name, concept, veg_type, jain_friendly, spice_level, allergens, price, prep_minutes, rating, image_url, matched_by}]}], empty_reason?: str, relaxable_suggestions?: list[str]}`
2. **`get_menu`**
   - *Input:* `{restaurant_id: str}`
   - *Output:* `{restaurant_id, name, city, cuisine, rating, open_hours, is_open, eta_minutes, eta_basis, dishes: [{dish_id, name, concept, veg_type, jain_friendly, spice_level, allergens, price, prep_minutes, rating, is_available, image_url, allowed: bool, blocked_reasons: list[str]}]}`
3. **`add_to_cart`**
   - *Input:* `{dish_id: str, quantity: int(0..50), mode: Literal["add","set"]="add", replace: bool=false, exclude_allergens?: list[Allergen]}`
   - *Output:* `{ok: true, cart: CartSummary}` or structured error (`CART_CONFLICT` with `current_restaurant`/`incoming_restaurant`, `DIET_BLOCKED`, `ALLERGEN_BLOCKED`, `RESTAURANT_CLOSED`, `DISH_UNAVAILABLE`, `INVALID_QUANTITY`).
4. **`view_cart`**
   - *Input:* `{}`
   - *Output:* `{cart_id, restaurant_id, restaurant_name, version, items: [{dish_id, name, unit_price, quantity, line_total, allergens, veg_type, jain_friendly, eligible, blocked_reasons}], subtotal, total, budget, over_budget, warnings: list[str]}`
5. **`preview_order`**
   - *Input:* `{max_total?: int, exclude_allergens?: list[Allergen]}`
   - *Output:* `{valid: true, confirmation_id, expires_at, cart_version, snapshot_hash, restaurant_id, restaurant_name, items, subtotal, total, eta_minutes, eta_basis, address_summary, diet_allergen_summary, cross_contact_warning, requires_ack: list[str], warnings: list[str]}`
6. **`place_order`**
   - *Input:* `{confirmation_id: str, acknowledge?: list[str], idempotency_key?: str}`
   - *Output:* `{order_id, status, restaurant_name, items, total, eta_minutes, eta_basis, placed_at, simulated: true}` or `APPROVAL_REQUIRED` / `ACK_REQUIRED` / `CONFIRMATION_STALE` / `CONFIRMATION_EXPIRED` / `CONFIRMATION_USED` (including `order_id` on replay).
7. **`track_order`**
   - *Input:* `{order_id: str}`
   - *Output:* `{order_id, status, restaurant_name, total, eta_minutes, eta_basis, simulated: true, placed_at, events: [{status, occurred_at, note}]}` (runs catch-up simulator before returning).
8. **`cancel_order`**
   - *Input:* `{order_id: str, reason?: str}`
   - *Output:* `{order_id, status: "CANCELLED", cancelled_at, note}` or `ORDER_NOT_CANCELLABLE` with current status.
