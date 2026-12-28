# Postgres verification evidence (supplement)

Run on 2026-12-28 against a real PostgreSQL 16.2 server (embedded pgserver build), same deterministic seed data (40 authors / 400 books / 300 customers / 6000 orders / 15012 items). Commands:

```
DATABASE_URL=postgres://postgres@localhost:5432/starter_db  python verifier.py starter   # exit 1
DATABASE_URL=postgres://postgres@localhost:5432/solution_db python verifier.py solution  # exit 0
```

## Starter (Postgres) — VERDICT: FAIL

```json
{
  "recent_queries": 226, "recent_ms": 174.9,
  "author_queries": 81, "author_ms": 250.1,
  "status_queries": 1, "status_ms": 19.3,
  "recent_ids_ok": true, "recent_items_ok": true,
  "revenue_ok": true, "status_ok": true,
  "has_status_created_index": false,
  "db_vendor": "postgresql"
}
FAIL perf: recent_orders queries 226 <= 5
FAIL perf: author_report queries 81 <= 3
FAIL schema: composite index (status, created_at) on shop_order
VERDICT: FAIL
```

EXPLAIN (status filter + recency order): `Seq Scan on shop_order`, cost 86.97.

## Solution (Postgres) — VERDICT: PASS

```json
{
  "recent_queries": 2, "recent_ms": 15.5,
  "author_queries": 1, "author_ms": 19.2,
  "status_queries": 1, "status_ms": 2.1,
  "recent_ids_ok": true, "recent_items_ok": true,
  "revenue_ok": true, "status_ok": true,
  "has_status_created_index": true,
  "order_indexes": [["created_at"], ["status", "created_at"], ["customer_id"]],
  "db_vendor": "postgresql"
}
PASS correctness: recent order ids / recent items present / author revenue total / status counts
PASS perf: recent_orders queries 2 <= 5
PASS perf: author_report queries 1 <= 3
PASS perf: status_summary queries 1 <= 3
PASS schema: composite index (status, created_at) on shop_order
VERDICT: PASS
```

EXPLAIN (same query): `Bitmap Index Scan on order_status_created_idx`, cost 38.99 — the composite index is used instead of a sequential scan.

Note: the local test harness connected over a Unix socket, so the settings HOST was pointed at the socket directory in the test copy only; the shipped code uses standard DATABASE_URL host/port and needs no change.
