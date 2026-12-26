# Twiggy Genie — Remote Streamable HTTP MCP Server (`/mcp`)

Twiggy Genie exposes an authenticated **Streamable HTTP MCP** server at `/mcp` built with the official Python MCP SDK (`mcp==1.30.0`, `stateless_http=True`, `json_response=True`).

---

## 1. Transport, Security & Identity

- **Endpoint:** `POST /mcp` (direct ASGI route — zero `307` redirect).
- **Authentication:** `Authorization: Bearer <token>` validated against `api_tokens` SHA-256 hash on every request.
  - Missing or invalid token → `401 AUTH_REQUIRED`
  - Revoked token → `401 TOKEN_REVOKED`
  - Expired token → `401 TOKEN_EXPIRED`
- **No Caller-Supplied `user_id`:** Zero tools accept `user_id`. All database reads and mutations derive ownership exclusively from the verified bearer token via `current_mcp_user_id`.
- **Origin Validation (`403 ORIGIN_DENIED`):** If an `Origin` header is present, only allowlisted origins (`CORS_ORIGINS`, `APP_BASE_URL`, and local MCP Inspector origins in non-production) are permitted. Non-browser clients omitting `Origin` are permitted per the MCP Streamable HTTP specification.
- **Rate Limiting:** Configurable `MCP_RATE_LIMIT_PER_MIN` (`120/min` default) backed by PostgreSQL `rate_limit_buckets`.
- **Sanitization:** `restaurants.description_quarantined` is never selected or returned by any MCP tool.

---

## 2. The 8 Mandatory Tools (`backend/app/mcp/tools.py`)

Every tool delegates directly to the shared service layer (`search_service.py`, `cart_service.py`, `confirmation_service.py`, `order_service.py`, `simulator.py`, `policy.py`). No parallel shortcut logic exists.

| Tool | Input Schema Highlights | Output & Error Guarantees |
|---|---|---|
| `search_restaurants` | `query?`, `city?`, `cuisine?`, `veg?`, `max_price?`, `min_rating?`, `max_eta?`, `exclude_allergens?`, `min_spice?`, `max_spice?`, `limit? (1..25)` | Grouped open restaurants with matching dishes, ETA + basis, or honest `empty_reason` & safe alternatives. |
| `get_menu` | `restaurant_id: str` | Restaurant summary (no `description`), `is_open`, `eta_minutes`, `hours_warning`, and per-dish `allowed` + `blocked_reasons`. |
| `add_to_cart` | `dish_id`, `quantity (0..50)`, `mode ("add"\|"set")`, `replace=false`, `exclude_allergens?` | Row-locked cart mutation (`set 0` removes line). Errors: `CART_CONFLICT`, `DIET_BLOCKED`, `ALLERGEN_BLOCKED`, `RESTAURANT_CLOSED`, `DISH_UNAVAILABLE`, `INVALID_QUANTITY`. |
| `view_cart` | `{}` | Live policy-revalidated cart items, server totals (`subtotal == total`), budget warning, and exclusions. |
| `preview_order` | `max_total?`, `exclude_allergens?` | Validates all restrictions, enforces hard `max_total`, flags `requires_ack` (`over_budget`, `high_value` `> ₹2,000`), binds SHA-256 `snapshot_hash` & single-use `confirmation_id`. |
| `place_order` | `confirmation_id`, `acknowledge?`, `idempotency_key?` | Claims confirmation atomically under cart lock, revalidates live DB state & hash, clears cart, schedules simulator (`simulated: true`). Handles `CONFIRMATION_USED` (returning `order_id`), `CONFIRMATION_STALE`, `CONFIRMATION_EXPIRED`, `ACK_REQUIRED`. |
| `track_order` | `order_id: UUID` | Ownership check + catches up overdue simulated stages sequentially (`PLACED → ACCEPTED → PREPARING → OUT_FOR_DELIVERY → DELIVERED`). |
| `cancel_order` | `order_id: UUID`, `reason?` | Ownership check + catch-up first; cancels only in `PLACED` or `ACCEPTED`, else `ORDER_NOT_CANCELLABLE`. |

---

## 3. Obtaining a Token & Connecting Clients

### Evaluator Token (`POST /api/eval/token`)
```powershell
$resp = Invoke-RestMethod -Method Post -Uri "http://127.0.0.1:8000/api/eval/token" `
  -ContentType "application/json" `
  -Body '{"diet":"veg","allergens":["peanut"],"city":"Bengaluru","budget":600}'
$TOKEN = $resp.token
```

### Personal MCP Token (Web User)
Sign in via `/api/login` (or `/api/signup`), then call `POST /api/tokens` with `X-CSRF-Token` to mint a copy-once token (`token_once`). Revoke via `DELETE /api/tokens/{id}`.

### MCP Inspector (Local Verification)
1. Start the API server (on Windows use `--loop app.main:selector_loop_factory` for `psycopg3` async compatibility):
```powershell
uvicorn app.main:app --app-dir backend --port 8000 --loop app.main:selector_loop_factory
```
2. Launch Inspector CLI or UI with Streamable HTTP transport:
```powershell
npx @modelcontextprotocol/inspector --cli "http://127.0.0.1:8000/mcp" --transport http --header "Authorization: Bearer $TOKEN" --method tools/list
```

### Cursor / Claude Desktop Snippet
Add to your MCP config once connected to a running local or HTTPS deployment:
```json
{
  "mcpServers": {
    "twiggy-genie": {
      "url": "https://<YOUR_HOST>/mcp",
      "headers": {
        "Authorization": "Bearer <YOUR_MCP_TOKEN>"
      }
    }
  }
}
```

### Compatibility Status
- Official Python SDK `ClientSession` over `streamable_http_client` (`http://127.0.0.1:8765/mcp` and ASGI): **verified** across all 8 tools.
- Hosted HTTPS client test (Cursor / Claude Desktop) & Inspector CLI check: scheduled once public deployment goes live in Phase 14 (ChatGPT custom MCP integration remains pending explicit ChatGPT workspace/OAuth verification).
