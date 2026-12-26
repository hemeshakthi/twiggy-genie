# Screen-to-API Matrix (`S01`–`S21`)

All web routes use same-origin `HttpOnly` cookie (`twiggy_session`) + `X-CSRF-Token` on mutations. `401` redirects to `/login?next=<current_path>`; `429` displays retry countdown; `5xx` preserves user draft/state and shows inline **Retry**.

| Screen | Route | Trigger / Action | Method & Endpoint | Request / Params | Response / State Update | Tests |
|---|---|---|---|---|---|---|
| **S01** | `/signup` | Submit signup | `POST /api/signup` | `{email, password, diet, allergens, city, budget}` | Sets cookie + CSRF, redirects `/` or `next`; `409` duplicate | `F4`, `E2` |
| **S01** | `/login` | Submit login | `POST /api/login` | `{email, password}` | Sets cookie + CSRF, redirects to `next`; `401` inline error | `F3`, `E8` |
| **S02** | `/setup` | Save profile defaults | `PATCH /api/me`, `POST /api/addresses` | `{city, diet, allergens, budget}` | Updates profile; unsupported city → `422` list | `E2`, `F2`, `T7` |
| **S03** | `/` | Load home discovery | `GET /api/me`, `GET /api/restaurants`, `GET /api/suggestions`, `GET /api/memory`, `GET /api/recent-searches` | `?city=...` | Renders location bar, meal/weather row, usual (`>=3`), restaurants | `P4`, `EV4`, `EV5`, `UE19` |
| **S04** | `/search` | Query/filter/sort | `GET /api/search` | `q, city, cuisine, diet, exclude_allergens, max_price, min_rating, max_eta, min_spice, max_spice, open_only, sort` | Updates URL params; renders dishes, `empty_reason`, soft filter chips | `F1`, `B1`, `T6`, `Q1`, `UE1` |
| **S05** | `/r/:id` | Load restaurant & menu | `GET /api/restaurants/{id}/menu` | `?q=&category=` | Menu with per-user `allowed`, `blocked_reasons`, `image_url` | `S1`, `T1`, `T3`, `E5`, `UE3` |
| **S06** | Dialog | Inspect dish / add | `GET /api/search` (for alternatives), `POST /api/cart/items` | `{dish_id, quantity, mode}` | Opens dish detail, variants, adds or shows `409 CART_CONFLICT` | `D1–D7`, `K1`, `B8` |
| **S07** | `/genie` | Load history / reset | `GET /api/chat`, `DELETE /api/chat` | `?conversation_id=` | Restores messages, last cards, pending preview; reset clears chat only | `C6`, `UE10` |
| **S07** | `/genie` | Send message (text/voice) | `POST /api/chat` | `{message_id, conversation_id, text, input_mode}` | SSE `tool_start`, `tool_result`, `cards`, `text_delta`, `clarify`, `preview`, `error`, `done`; refetches `/api/cart` after tool events | `C1–C8`, `GD1–GD8`, `R1`, `R2`, `EV3`, `V1–V4` |
| **S08** | `/cart` | View / mutate cart | `GET /api/cart`, `POST /api/cart/items` | `{dish_id, quantity, mode:"add"\|"set", replace}` | Authoritative cart, budget meter, explicit replace modal on `409` | `K1–K3`, `R5`, `B8` |
| **S09** | `/checkout` | Generate preview | `POST /api/cart/preview` | `{max_total?}` | Returns `confirmation_id`, `expires_at`, `requires_ack`, cross-contact notice | `B2–B4`, `B6`, `B7`, `D11`, `X8` |
| **S09** | `/checkout` | Place order | `POST /api/orders`, `POST /api/orders/{id}/approve` | `{confirmation_id, acknowledge[], idempotency_key}` | Redirects `/orders/:id`; handles `CONFIRMATION_STALE/EXPIRED/USED`, `ACK_REQUIRED`, `APPROVAL_REQUIRED` | `X1–X8`, `T2`, `T4`, `T5`, `AP1`, `R6`, `UE24` |
| **S10** | `/orders/:id` | Track & cancel | `GET /api/orders/{id}`, `GET /api/orders/{id}/events`, `POST /api/orders/{id}/cancel` | SSE stream + cancel body | Live timeline + simulated label; reconnect refetches `GET /api/orders/{id}` | `O1–O3`, `R3`, `R4`, `SIM1`, `UE11` |
| **S11** | `/orders` | List & reorder | `GET /api/orders`, `POST /api/cart/items` | - | Lists orders; Reorder rechecks current eligibility/prices before adding | `O3`, `S11` |
| **S12** | `/profile` | Edit profile & addresses | `PATCH /api/me`, `GET/POST/DELETE /api/addresses`, `POST /api/logout` | Profile/address JSON | Saves profile & revokes pending previews; logout clears cookie | `E2`, `E4`, `D8`, `AP1` |
| **S13** | `/profile/memory` | View / delete memories | `GET /api/memory`, `DELETE /api/memory/{id}`, `DELETE /api/memory` | - | Lists real history-backed items; deletes immediately | `P5`, `EV4`, `E6`, `E7`, `E9` |
| **S14** | `/profile/connect` | Manage MCP tokens | `GET/POST/DELETE /api/tokens[/{id}]`, `GET /health/ready` | `{label, expires_in_days}` | Shows raw token once on create; revokes immediately | `M1`, `M2`, `M7` |
| **S15** | `/g/:invite` | Group ordering | `POST /api/groups`, `POST /api/groups/join/{token}`, `GET /api/groups/{id}`, `POST /api/groups/{id}/items`, `DELETE /api/groups/{id}/members/{mid}`, `POST /api/groups/{id}/preview`, `POST /api/groups/{id}/orders` | Guest diet/allergens, `dish_id`, `qty`, `mode` | Per-participant enforcement, owner-only preview/place, informational split | `D12`, `S4`, `G1–G6`, `GP1–GP4`, `UE17`, `UE18` |
| **S16** | `/compare` | Compare restaurants | `GET /api/restaurants/compare?ids=...` | Comma-separated IDs | Real fields side-by-side (`Not provided` if missing) | `EX3` |
| **S17** | `/saved` | Favourites, meals, searches | `GET/POST/DELETE /api/favourites`, `/api/saved-meals`, `/api/recent-searches`, `POST /api/saved-meals/{id}/load` | Dish/restaurant IDs | Revalidates saved meal against current profile/open before loading cart | `EX1`, `EX2` |
| **S18** | `/suggestions` | Context recommendations | `GET /api/suggestions` | `?opt_out=` | IST meal period + weather (or time-only fallback with reason) | `P4`, `EV5`, `UE19` |
| **S19** | Overlay in `S07` | Voice input/readback | Browser Web Speech API + `POST /api/chat` | `{input_mode:"voice", text}` | Editable transcript before submit; TTS read-back; barge-in stops speech | `V1–V4`, `UE16` |
| **S20** | Drawer / `/notices` | Notices | `GET /api/notices`, `POST /api/notices/{id}/dismiss` | - | Real persisted order/group notices | `EX5` |
| **S21** | Global | Offline / Error / Reauth | Browser `online/offline`, `GET /health/ready` | - | Disables writes offline; preserves draft/cart; post-login route recovery | `UE7–UE13`, `UE22–UE24` |
