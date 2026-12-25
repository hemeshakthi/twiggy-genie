# Implementation status (local tests only; nothing is deployed)
| Req | Status | Evidence / missing |
|---|---|---|
| REQ-M1 | Partial | signup, login, tokens, F4. Missing: profile edit, address |
| REQ-M2a | Partial | dish search with price and ETA. Missing: menus, cuisine, veg and rating filters |
| REQ-M2b, M2c, M3 | Not started | cart, orders, simulator, MCP |
| REQ-EVAL | Partial | endpoint and F2, F3; not live, not yet tried on /mcp |
| REQ-M4, M6 | Not started | |
| REQ-M5 | Partial | diet and allergen filter in search only |
| REQ-ENG | Partial | 17 tests, README. Missing: ARCHITECTURE.md in repo root, migrations, deployment |
| G1-G3, bonus | Not started | |

Hybrid search: exact, alias, trigram, full text, RRF built. Restriction guard, LLM intent and LLM concept selection (step 4) and the benchmark (step 5) not built.
