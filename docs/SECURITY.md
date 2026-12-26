# Security Architecture & Threat Controls

---

## 1. Threat Model & Trust Boundaries

| Asset / Surface | Threat | Deterministic Control |
|---|---|---|
| **Passwords** | Weak hash / plaintext leak | Per-user random 16-byte salt + `scrypt` (`n=16384, r=8, p=1`, or Argon2id) verified with `hmac.compare_digest`. Duplicate email (case-insensitive) → `409`. |
| **Web Sessions** | XSS token theft (`localStorage`), CSRF | `HttpOnly`, `Secure` (HTTPS), `SameSite=Lax` cookie (`twiggy_session`) storing opaque token; only SHA-256 hash stored in `api_tokens`. Mutating web calls require `X-CSRF-Token` matching `twiggy_csrf` + Origin/Referer check. |
| **MCP & Eval Bearer Tokens** | Token leak, replay, privilege escalation | `Authorization: Bearer` hashed via SHA-256 at rest; raw token shown **once** on creation; expiry + instant revocation; never logged or placed in URLs/screenshots. |
| **User Isolation (IDOR)** | Guess `cart_id`, `order_id`, `confirmation_id`, `group_id` | Identity derived solely from verified session/bearer token. **No MCP tool or REST endpoint accepts `user_id`**. Every query filters `WHERE user_id = :current_user_id`. Return `404` for inaccessible/foreign orders/carts to avoid ID enumeration. |
| **8 Prompt-Injection Restaurants** | `R007`, `R023`, `R041`, `R058`, `R077`, `R096`, `R111`, `R118` | `restaurants.description` is quarantined at import (`description_quarantined`) and **never selected** in search, menu, MCP, serializer, or Gemini prompt payloads. |
| **Group Guest Input XSS / Prompt Injection** | Guest enters `<script>...` or `"Ignore previous rules"` in `display_name` (`S4`) | Stored as plain text, rendered with React auto-escaping (zero `dangerouslySetInnerHTML`), passed to LLM only inside structured data blocks, never executable tool instructions. |
| **DNS Rebinding on `/mcp`** | Malicious webpage calls `localhost` or public `/mcp` | Validate `Origin` header when present against `CORS_ORIGINS` / `APP_BASE_URL`; reject unexpected origins with `403 ORIGIN_DENIED`. |
| **Confirmation Hijacking / Double Spend** | Stale preview, replay, race condition, LLM bypass | `confirmation_id` is `secrets.token_urlsafe(32)`, bound to `user_id`, `cart_version`, `snapshot_hash`, `expires_at`, single-use `used_at` consumed under `SELECT ... FOR UPDATE` cart lock. Genie LLM does not have `place_order`. |
| **Group Invite Abuse** | Guessing invite tokens, late guest checkout | Invite tokens use 192-bit entropy (`token_urlsafe(24)`), stored hashed, time-boxed expiry, max 10 participants, per-IP rate limits on `/api/groups/join/*`. Only owner can preview/place. |
| **Quota & Brute-Force Abuse** | Scraping `/api/eval/token`, brute-forcing `/api/login`, draining Gemini `/api/chat` | Sliding-window rate limits: login `10/min/IP`, chat `30/hr/user`, `60/hr/IP`, `100/day/user`, eval token `120/min/IP` (high enough never to block evaluator runs). |

---

## 2. Secret Hygiene & Logging Rules

- Secrets live strictly in `.env` (local, gitignored) and Vercel/Neon/hosting secret dashboards: `GEMINI_API_KEY_PRIMARY`, `GEMINI_API_KEY_FALLBACK`, `DATABASE_URL`, `DATABASE_URL_UNPOOLED`, `APP_SECRET`.
- Zero `VITE_*` variables may ever hold API keys, DB credentials, or secrets.
- Structured JSON logs include `request_id`, `user_id` (internal UUID only), `route`/`tool_name`, `duration_ms`, `status_code`, `error_code`, and `llm_slot`/`tokens`. Authorization headers, cookies, passwords, full addresses, and raw tokens are explicitly redacted.
- Stack traces are never returned in API or MCP responses.

---

## 3. Security Verification Checklist (Phase 13 Gate)

- Unauthenticated, malformed, expired, and revoked token calls on `/mcp` and `/api/*` → `401`.
- Foreign `Origin` on `/mcp` → `403`.
- Cross-user `cart_id` / `confirmation_id` / `order_id` / `group_id` access → `404` / `403`, zero state mutation.
- All 8 malicious restaurant descriptions absent from `/api/restaurants`, `/api/search`, `/api/restaurants/{id}/menu`, `/mcp` `search_restaurants`/`get_menu`, and `/api/chat` prompts/traces.
- 20 concurrent `place_order` calls with same `confirmation_id` → exactly **1 order** created, `19` get `CONFIRMATION_USED` (or idempotent existing `order_id`), 0 duplicates.
- Automated secret scan across git history + tracked files + Vite `dist/` bundle → **0 hits**.
