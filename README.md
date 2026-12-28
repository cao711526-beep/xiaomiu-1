# Django + Postgres Performance Optimization — Engineering Exercise

**Difficulty:** Medium · **Stack:** Django 5.1, PostgreSQL (SQLite-compatible for local verification)
**中文摘要：** 这是一道可运行、可自动验证的 Django + Postgres 性能优化工程题。初始代码能跑但慢（N+1 查询、逐作者聚合、缺复合索引）；你的任务是在不改变返回结果的前提下把三个接口优化到达标线，verifier 会自动判定功能正确性与性能。

## Background
A small online bookstore dashboard exposes three JSON endpoints backed by
`shop/services.py`:

| Endpoint | Function | Symptom |
|---|---|---|
| `GET /api/recent-orders/?limit=50` | `recent_orders_with_details` | Hundreds of SQL queries for 50 orders (N+1 on customer, items, book) |
| `GET /api/author-sales/` | `author_sales_report` | One (or more) queries per author; revenue summed in Python |
| `GET /api/status-summary/?days=90` | `orders_by_status_since` | Loads every matching order row into Python; no index supports the status + date filter |

Seed data (deterministic, `seed_data` command): 40 authors, 400 books,
300 customers, 6,000 orders, ~15,000 order items.

## Your task
Starting from `starter/`, optimize so that **results stay identical** while:

1. `recent_orders_with_details(50)` executes **≤ 5 SQL queries**.
2. `author_sales_report()` executes **≤ 3 SQL queries** (cancelled orders excluded from units/revenue).
3. `orders_by_status_since(90)` executes **≤ 3 SQL queries** and aggregates in the database, not in Python.
4. `shop_order` has a **composite index on `(status, created_at)`** (via a Django migration), so the status/date filter can use an index scan on PostgreSQL.

## Constraints
- Do not change the JSON shape or ordering of any endpoint/function.
- Do not cache results, hard-code seed values, or shrink the seed data.
- Keep the code working on PostgreSQL via `DATABASE_URL`
  (e.g. `postgres://user:pass@host:5432/dbname`); SQLite is only a local fallback.
- Only `shop/services.py`, `shop/models.py` and migrations should need changes.

## How to run
```bash
cd starter            # or solution/
python -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python manage.py migrate
.venv/bin/python manage.py seed_data          # --orders N to scale
.venv/bin/python manage.py runserver
# Postgres instead of SQLite:
docker compose up -d   # from repo root, see docker-compose.yml
DATABASE_URL=postgres://shop:shop@localhost:5432/shop .venv/bin/python manage.py migrate
DATABASE_URL=postgres://shop:shop@localhost:5432/shop .venv/bin/python manage.py seed_data
```

## Acceptance (verifier)
```bash
python verifier.py starter     # expected: VERDICT: FAIL (exit 1)
python verifier.py solution    # expected: VERDICT: PASS (exit 0)
python verifier.py <your_dir>  # grade your own attempt
# Against real Postgres:
DATABASE_URL=postgres://shop:shop@localhost:5432/shop python verifier.py solution
```
The verifier creates a throwaway database, migrates, seeds 6,000 orders,
then checks: recent-order ids/items, author revenue total and status counts
against independent oracle queries; query-count thresholds above; and the
presence of the `(status, created_at)` index. It also prints the first
`EXPLAIN` line for `WHERE status='paid' ORDER BY created_at DESC LIMIT 50`
— on PostgreSQL an optimized schema uses `order_status_created_idx`
(Index Scan / Bitmap Index Scan), the starter shows `Seq Scan on shop_order` (SQLite equivalents: `SEARCH ... USING INDEX` vs `SCAN`).

## Hints (spoiler-light)
- `select_related` for FK, `prefetch_related` (with a tuned queryset) for reverse FK.
- `annotate()` + `Sum(F(...) * F(...), filter=...)` pushes aggregation into SQL.
- `values(...).annotate(Count(...))` for grouped counts.
- `Meta.indexes = [Index(fields=["status", "-created_at"])]` + `makemigrations`.

## Layout
- `starter/` — runnable slow version (the exercise workspace)
- `solution/` — reference solution (see `SOLUTION_NOTES.md`)
- `verifier.py` — automated grader (correctness + performance + schema)
- `EVIDENCE.md` — real captured verifier output for both ends (SQLite)
- `EVIDENCE_POSTGRES.md` — same verification run against real PostgreSQL 16.2
- `docker-compose.yml` — PostgreSQL 16 for full-stack verification

## Source & license
All exercise code, seed data and text in this package are **original work**
written for this task; no third-party code or data is included.
Django is used under the BSD-3-Clause license; PostgreSQL under the
PostgreSQL License; psycopg under the LGPL-3.0. Those projects are
dependencies only and are not redistributed here.
