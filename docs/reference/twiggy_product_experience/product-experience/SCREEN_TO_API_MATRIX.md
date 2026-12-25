# Screen to API matrix
Only rows marked **Built** exist. Web auth will be an HttpOnly, SameSite cookie with a CSRF header (to build); MCP and API clients use bearer tokens.
Common: 401 go to login and return; 429 show wait time; 5xx or timeout inline Retry. GETs retry twice; writes are not retried blindly.

| ID | Screen | Action | Method and path | Request | Response | Status | Tests |
|---|---|---|---|---|---|---|---|
| A1 | S01 | sign up | POST /api/signup | email, password, diet, allergens, city, budget | token | Built | F4 |
| A2 | S01 | log in | POST /api/login | email, password | token | Built | F3 |
| A3 | S02,S12 | read profile | GET /api/me | - | profile | Built | F2 |
| A4 | S03,S04 | search dishes | GET /api/search | q, max_price, max_eta | results, eta_basis | Built | F1 |
| A5 | S02,S12 | update profile | PATCH /api/me | profile fields | profile | Planned | E2 |
| A6 | S12 | addresses | GET/POST/DELETE /api/addresses | label, lat, lng | list | Planned | E4 |
| A7 | S03,S04 | restaurants | GET /api/restaurants | city filters, sort | list | Planned | T6 |
| A8 | S05,S06 | menu | GET /api/restaurants/{id}/menu | - | dishes, blocked_reasons | Planned | S1 |
| A9 | S06-S08 | add/set | POST /api/cart/items | dish_id, qty, mode, replace | cart | Planned | K1,K2 |
| A10 | S08 | view cart | GET /api/cart | - | cart, version | Planned | R5 |
| A11 | S09 | preview | POST /api/cart/preview | max_total? | confirmation | Planned | X8 |
| A12 | S09 | approve | POST /api/orders | confirmation_id, acknowledge | order | Planned | X3,X5,X6 |
| A13 | S10,S11 | list, detail | GET /api/orders[/{id}] | - | orders, events | Planned | O3 |
| A14 | S10 | live status | GET /api/orders/{id}/events | - | SSE | Planned | R3 |
| A15 | S10 | cancel | POST /api/orders/{id}/cancel | - | order | Planned | O1 |
| A16 | S07 | chat | POST /api/chat (streamed) | message_id, text | events: text, tool, cards, error | Planned | R1,EV3 |
| A17 | S07 | history, reset | GET/DELETE /api/chat | - | messages | Planned | C6 |
| A18 | S13 | memory | GET /api/memory, DELETE /api/memory/{id} | - | items | Planned | E6 |
| A19 | S14 | tokens | POST/DELETE /api/tokens | label | token shown once | Planned | M2 |
| A20 | S15 | group | POST /api/groups, /join, /items, DELETE /members/{id} | - | group | Planned | G1-G6 |
| A21 | S03 | context | GET /api/suggestions | - | dishes, reason, weather or null | Planned | P4,EV5 |
