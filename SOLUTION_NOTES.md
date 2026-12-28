# Reference solution notes

Three independent fixes, one per problem class:

1. **N+1 (`recent_orders_with_details`)** — `select_related("customer")` plus
   `prefetch_related(Prefetch("items", queryset=OrderItem.objects.select_related("book")))`.
   226 queries → 2 (orders+customer join, then one items+book prefetch).
2. **Per-author aggregation (`author_sales_report`)** — single
   `Author.objects.annotate(units=Sum(...), revenue=Sum(F(qty)*F(price), filter=~Q(...cancelled)))`.
   81 queries → 1; the database does the arithmetic.
3. **Python-side counting + missing index (`orders_by_status_since`)** —
   `values("status").annotate(Count("id"))` (1 query, 4 rows returned instead of
   thousands) plus composite index `(status, -created_at)` and `(-created_at)`
   on `Order`, `(order, book)` on `OrderItem`, shipped as a migration.
   EXPLAIN flips from full scan to index search/scan.

Measured numbers: see `EVIDENCE.md` (real verifier output, SQLite local run;
query counts are database-independent, timings are indicative only).
On PostgreSQL, additionally verify with:
`EXPLAIN ANALYZE SELECT ... WHERE status='paid' ORDER BY created_at DESC LIMIT 50;`
expecting `Index Scan using order_status_created_idx`.
