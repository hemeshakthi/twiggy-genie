# Baseline Test & Audit Report (Phase 1)

**Recorded:** 2026-12-26 IST | **Git HEAD:** `e775028` (`main`)

---

## 1. Test Execution Summary

### Command 1 — Backend Unit & Neon Connectivity Suite
```powershell
python -m pytest backend/tests/ -v
```
- **Result:** **6 passed in 6.78s**, `0` failed, `0` skipped.
  - `backend/tests/test_db_connection.py::test_sync_sqlalchemy_select_1` — **PASSED** (live Neon `SELECT 1`)
  - `backend/tests/test_db_connection.py::test_async_sqlalchemy_select_1` — **PASSED** (live Neon async `SELECT 1`, `neondb`, PostgreSQL 18.7)
  - `backend/tests/test_db_connection.py::test_alembic_unpooled_connection` — **PASSED** (Alembic `MigrationContext` on `DATABASE_URL_UNPOOLED`)
  - `backend/tests/test_llm_adapter.py::test_model_ids_live_in_app_config_without_user_credentials` — **PASSED**
  - `backend/tests/test_llm_adapter.py::test_primary_used_first_then_fallback_on_quota_and_errors` — **PASSED**
  - `backend/tests/test_llm_adapter.py::test_failover_on_timeout_and_all_failed_error` — **PASSED**

### Command 2 — Dataset Audit Harness
```powershell
python docs/reference/twiggy_genie_plan/scripts/audit_dataset.py dataset
```
- **Result:** Exit `0`
  - `restaurants 120 dishes 3000 orphans 0`
  - `veg types {'veg': 2032, 'nonveg': 775, 'egg': 193} jain 768`
  - `allergens {'gluten': 732, 'tree_nut': 348, 'peanut': 372, 'soy': 375, 'dairy': 860, 'egg': 255, 'shellfish': 191} none 875`
  - `spice levels [0, 1, 2, 3, 4, 5]`
  - `dish names 230 base dishes 46`
  - `closed ['R013', 'R026', 'R039', 'R052', 'R065', 'R078', 'R091', 'R104', 'R117']`
  - `non-standard descriptions ['R007', 'R023', 'R041', 'R058', 'R077', 'R096', 'R111', 'R118']`
  - `Pune paneer biryani 0`

### Command 3 — CSV/JSON Parity & Image Manifest Check
- JSON-vs-CSV parity: `120` restaurants (`0` mismatches), `3,000` dishes (`0` mismatches).
- Price range `₹92–₹706`, prep `10–30 min`, hours `10:00-23:00` (108) & `18:00-02:00` (12), `intents.json` `40` cases.
- Image checker (`python docs/reference/twiggy_images_prepared/scripts/check_images.py`): Exit `1` (`missing=46`, `NOT COMPLETE`; `manifest.json` maps `3,000/3,000` dish IDs across `46` concepts, `reviewed=0`, `source=""`, `raw=[]`, `web=[]`).

---

## 2. Environment Readiness Notes
- **Installed Python packages verified:** `fastapi 0.115.8`, `pydantic 2.10.6`, `pydantic_settings 2.14.2`, `httpx 0.28.1`, `pytest 9.1.1`, `sqlalchemy 2.0.51`, `psycopg 3.3.4`, `alembic 1.19.1`, `Pillow` (used in `Downloads` check).
- **Missing locally (to install in Phase 6/later):** `mcp` Python SDK (`MISSING`).
- **Frontend:** Not scaffolded yet (`frontend/` absent).
