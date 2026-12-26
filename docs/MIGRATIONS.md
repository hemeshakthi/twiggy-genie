# Database Migrations & Seeding Guide

---

## 1. Neon Connection Strategy
- **Runtime traffic (`DATABASE_URL`):** Uses Neon's `-pooler` endpoint with `psycopg` v3 (`postgresql+psycopg://`), `pool_pre_ping=True`, and `NullPool` when `VERCEL` (or `DB_USE_NULL_POOL=true`) is set.
- **Schema migrations (`DATABASE_URL_UNPOOLED`):** `backend/migrations/env.py` selects `DATABASE_URL_UNPOOLED` with `pool.NullPool` so DDL transactions run directly against Neon without transaction-pooler session restrictions.
- **Local DNS resilience:** `resolve_connect_args()` in `backend/app/core/config.py` tests `socket.getaddrinfo(host, 5432)` and only falls back to Google DoH `hostaddr` if the local DNS resolver refuses lookup, keeping the Neon SNI hostname and `sslmode=require` intact.

---

## 2. Migration History

| Revision | Description | Applied on Neon |
|---|---|---|
| `0001_phase3_foundation` | Enables `pg_trgm`; creates `food_ontology`, `restaurants`, `dishes`, `users` (with `uq_users_email_lower`), `addresses`, `profiles` (with `fk_profiles_default_address`), `api_tokens`, `rate_limit_buckets`. | Yes (`alembic current` -> `0001_phase3_foundation (head)`) |

### Commands
```powershell
# Upgrade to latest revision from empty or existing DB
Push-Location backend; python -m alembic upgrade head; Pop-Location

# Inspect current DB head
Push-Location backend; python -m alembic current; Pop-Location
```

---

## 3. Idempotent Dataset Seeding (`scripts/seed_database.py`)

```powershell
python scripts/seed_database.py
```

- Reads `dataset/restaurants.json`, `dataset/restaurants.csv`, `dataset/dishes.json`, and `dataset/dishes.csv`.
- Validates JSON/CSV parity, valid ranges (`price > 0`, `prep_minutes > 0`, `spice_level 0..5`, `price_band 1..4`, coordinates, supported cities, `0` orphan restaurant IDs), and fails loudly (`DatasetValidationError`) with a machine-readable quarantine list before touching the DB (`E1`).
- Upserts `46` concepts (`food_ontology`), `120` restaurants (`restaurants`, storing `description` strictly in `description_quarantined`), and `3,000` dishes (`dishes`) idempotently (`ON CONFLICT DO UPDATE`).
- Verified idempotency across two consecutive runs on Neon: `db_concepts=46`, `db_restaurants=120`, `db_dishes=3000`, `quarantined_rows=0`.
