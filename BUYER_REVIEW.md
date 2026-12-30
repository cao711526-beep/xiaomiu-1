# Buyer review guide — Task #12842

Django + PostgreSQL performance-optimization exercise. Everything below was
run for real; this page just points to where each result lives so review
takes a minute.

## Real-environment evidence (PostgreSQL 16.2)

Full captured output: `EVIDENCE_POSTGRES.md`
(SQLite run: `EVIDENCE.md`.)

Same deterministic seed for both ends: 40 authors / 400 books / 300
customers / 6,000 orders / 15,012 items.

| Check | Starter | Reference solution | Bar |
|---|---|---|---|
| Recent orders queries | 226 | **2** | ≤ 5 |
| Author sales queries | 81 | **1** | ≤ 3 |
| Status summary queries | 1 | **1** | ≤ 3 |
| Correctness (ids, items, revenue, status counts) | all true | all true | identical results |
| `(status, created_at)` composite index | absent | present | required |
| EXPLAIN, status + recency | `Seq Scan on shop_order` | `Bitmap Index Scan on order_status_created_idx` | index used |
| Verifier verdict | FAIL (expected) | **PASS** | — |

## Reproduce it

```bash
python verifier.py starter    # VERDICT: FAIL
python verifier.py solution   # VERDICT: PASS
```

Against PostgreSQL, set `DATABASE_URL` first (see README, "Acceptance").

## Where things are

- `starter/` — runnable slow version (the exercise workspace)
- `solution/` — reference solution, notes in `SOLUTION_NOTES.md`
- `verifier.py` — automated grader: correctness + query counts + index
- `EVIDENCE_POSTGRES.md` — real PostgreSQL 16.2 run, both ends
- `EVIDENCE.md` — SQLite run, both ends
- `docker-compose.yml` — PostgreSQL 16 for full-stack verification
