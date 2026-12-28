#!/usr/bin/env python3
"""Verifier for the Django + Postgres performance-optimization exercise.

Usage:  python verifier.py <project_dir> [--orders 6000]
Creates a throwaway SQLite DB (or uses DATABASE_URL if set, e.g. Postgres),
migrates, seeds deterministic data, then checks correctness + performance.
Exit code 0 = PASS, 1 = FAIL.
"""
import argparse, json, os, subprocess, sys, tempfile, time
from pathlib import Path

THRESHOLDS = {"recent_queries": 5, "author_queries": 3, "status_queries": 3}

CHILD = r'''
import json, os, sys, time
sys.path.insert(0, os.getcwd())
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
import django; django.setup()
from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.db.models import Sum, F, Count
from shop import services
from shop.models import Order, OrderItem

def measure(fn):
    with CaptureQueriesContext(connection) as ctx:
        t0 = time.perf_counter(); result = fn(); dt = time.perf_counter() - t0
    return result, len(ctx), round(dt * 1000, 1)

recent, rq, rt = measure(lambda: services.recent_orders_with_details(50))
authors, aq, at = measure(services.author_sales_report)
status, sq, st = measure(lambda: services.orders_by_status_since(90))

# Independent correctness oracles (computed differently from services)
exp_recent_ids = list(Order.objects.order_by("-created_at").values_list("id", flat=True)[:50])
exp_revenue = OrderItem.objects.exclude(order__status="cancelled").aggregate(
    v=Sum(F("quantity") * F("unit_price")))["v"]
got_revenue = sum(float(a["revenue"]) for a in authors)
from datetime import timedelta
from django.utils import timezone
exp_status = {r["status"]: r["n"] for r in Order.objects.filter(
    created_at__gte=timezone.now() - timedelta(days=90)).values("status").annotate(n=Count("id"))}
got_status = {r["status"]: r["orders"] for r in status}

with connection.cursor() as cur:
    tables = connection.introspection.table_names(cur)
    constraints = connection.introspection.get_constraints(cur, "shop_order")
index_cols = [tuple(c["columns"]) for c in constraints.values() if c["index"]]
has_status_index = any(cols[:2] == ("status", "created_at") for cols in index_cols)

# EXPLAIN for the status-summary query (Postgres: shows Index Scan when indexed)
qs = Order.objects.filter(status="paid").order_by("-created_at")[:50]
try:
    explain = qs.explain()
except Exception as e:
    explain = f"EXPLAIN unavailable: {e}"

print(json.dumps({
    "recent_queries": rq, "recent_ms": rt,
    "author_queries": aq, "author_ms": at,
    "status_queries": sq, "status_ms": st,
    "recent_ids_ok": [r["id"] for r in recent] == exp_recent_ids,
    "recent_items_ok": all(len(r["items"]) >= 1 for r in recent),
    "revenue_ok": abs(got_revenue - float(exp_revenue)) < 0.01,
    "status_ok": got_status == exp_status,
    "has_status_created_index": has_status_index,
    "order_indexes": [list(c) for c in index_cols],
    "explain_first_line": explain.splitlines()[0] if explain else "",
    "db_vendor": connection.vendor,
}))
'''

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("project_dir")
    ap.add_argument("--orders", type=int, default=6000)
    args = ap.parse_args()
    proj = Path(args.project_dir).resolve()
    env = dict(os.environ)
    tmp = None
    if not env.get("DATABASE_URL"):
        tmp = tempfile.mkdtemp(prefix="verify12842-")
        env["DATABASE_URL"] = f"sqlite:///{tmp}/verify.sqlite3"
    py = sys.executable
    for cmd in ([py, "manage.py", "migrate", "--noinput"],
                [py, "manage.py", "seed_data", "--orders", str(args.orders)]):
        r = subprocess.run(cmd, cwd=proj, env=env, capture_output=True, text=True)
        if r.returncode:
            print(r.stdout, r.stderr); print("FAIL: setup command failed"); return 1
        print("$", " ".join(cmd[1:])); print(r.stdout.strip()[-300:])
    r = subprocess.run([py, "-c", CHILD], cwd=proj, env=env, capture_output=True, text=True)
    if r.returncode:
        print(r.stdout, r.stderr); print("FAIL: measurement crashed"); return 1
    m = json.loads(r.stdout.strip().splitlines()[-1])
    print(json.dumps(m, indent=2, ensure_ascii=False))
    checks = [
        ("correctness: recent order ids", m["recent_ids_ok"]),
        ("correctness: recent items present", m["recent_items_ok"]),
        ("correctness: author revenue total", m["revenue_ok"]),
        ("correctness: status counts", m["status_ok"]),
        (f"perf: recent_orders queries {m['recent_queries']} <= {THRESHOLDS['recent_queries']}",
         m["recent_queries"] <= THRESHOLDS["recent_queries"]),
        (f"perf: author_report queries {m['author_queries']} <= {THRESHOLDS['author_queries']}",
         m["author_queries"] <= THRESHOLDS["author_queries"]),
        (f"perf: status_summary queries {m['status_queries']} <= {THRESHOLDS['status_queries']}",
         m["status_queries"] <= THRESHOLDS["status_queries"]),
        ("schema: composite index (status, created_at) on shop_order", m["has_status_created_index"]),
    ]
    for name, ok in checks:
        print(("PASS " if ok else "FAIL ") + name)
    passed = all(ok for _, ok in checks)
    print("VERDICT:", "PASS" if passed else "FAIL")
    return 0 if passed else 1

if __name__ == "__main__":
    sys.exit(main())
