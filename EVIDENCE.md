# Verification evidence (real captured output)

Environment: Python 3.12.3, Django 5.1.15, psycopg 3.3.11.
No PostgreSQL server or Docker was available on the build machine
(`psql`/`postgres`/`docker` not installed; an embedded-Postgres attempt via
`pgserver` failed to load its bundled libpq), so both ends were verified on
SQLite through the same `DATABASE_URL` mechanism. Query counts and index
presence are database-independent; the package ships `docker-compose.yml`
and the verifier accepts `DATABASE_URL=postgres://...` unchanged for
full PostgreSQL verification (EXPLAIN then reports Index Scan vs Seq Scan).

## Starter (expected FAIL)
Command: `.venv/bin/python verifier.py starter` → exit code 1
```
$ manage.py migrate --noinput
08_alter_user_username_max_length... OK
  Applying auth.0009_alter_user_last_name_max_length... OK
  Applying auth.0010_alter_group_name_max_length... OK
  Applying auth.0011_update_proxy_permissions... OK
  Applying auth.0012_alter_user_first_name_max_length... OK
  Applying shop.0001_initial... OK
$ manage.py seed_data --orders 6000
seeded authors=40 books=400 customers=300 orders=6000 items=15012
{
  "recent_queries": 226,
  "recent_ms": 82.3,
  "author_queries": 81,
  "author_ms": 159.3,
  "status_queries": 1,
  "status_ms": 11.1,
  "recent_ids_ok": true,
  "recent_items_ok": true,
  "revenue_ok": true,
  "status_ok": true,
  "has_status_created_index": false,
  "order_indexes": [
    [
      "customer_id"
    ]
  ],
  "explain_first_line": "4 0 0 SCAN shop_order",
  "db_vendor": "sqlite"
}
PASS correctness: recent order ids
PASS correctness: recent items present
PASS correctness: author revenue total
PASS correctness: status counts
FAIL perf: recent_orders queries 226 <= 5
FAIL perf: author_report queries 81 <= 3
PASS perf: status_summary queries 1 <= 3
FAIL schema: composite index (status, created_at) on shop_order
VERDICT: FAIL
```

## Solution (expected PASS)
Command: `.venv/bin/python verifier.py solution` → exit code 0
```
$ manage.py migrate --noinput
08_alter_user_username_max_length... OK
  Applying auth.0009_alter_user_last_name_max_length... OK
  Applying auth.0010_alter_group_name_max_length... OK
  Applying auth.0011_update_proxy_permissions... OK
  Applying auth.0012_alter_user_first_name_max_length... OK
  Applying shop.0001_initial... OK
$ manage.py seed_data --orders 6000
seeded authors=40 books=400 customers=300 orders=6000 items=15012
{
  "recent_queries": 2,
  "recent_ms": 9.2,
  "author_queries": 1,
  "author_ms": 13.6,
  "status_queries": 1,
  "status_ms": 2.1,
  "recent_ids_ok": true,
  "recent_items_ok": true,
  "revenue_ok": true,
  "status_ok": true,
  "has_status_created_index": true,
  "order_indexes": [
    [
      "customer_id"
    ],
    [
      "created_at"
    ],
    [
      "status",
      "created_at"
    ]
  ],
  "explain_first_line": "5 0 0 SEARCH shop_order USING INDEX order_status_created_idx (status=?)",
  "db_vendor": "sqlite"
}
PASS correctness: recent order ids
PASS correctness: recent items present
PASS correctness: author revenue total
PASS correctness: status counts
PASS perf: recent_orders queries 2 <= 5
PASS perf: author_report queries 1 <= 3
PASS perf: status_summary queries 1 <= 3
PASS schema: composite index (status, created_at) on shop_order
VERDICT: PASS
```

## Before / after (same seed: 6,000 orders, 15,012 items)
| Metric | Starter | Solution |
|---|---|---|
| recent_orders(50) queries | 226 | 2 |
| recent_orders(50) time | 82.3 ms | 9.2 ms |
| author_sales queries | 81 | 1 |
| author_sales time | 159.3 ms | 13.6 ms |
| status_summary time | 11.1 ms | 2.1 ms |
| (status, created_at) index | absent (SCAN) | present (SEARCH USING INDEX) |
| Correctness oracles | all pass | all pass |
