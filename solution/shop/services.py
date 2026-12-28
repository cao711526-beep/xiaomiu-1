"""Optimized: select_related/prefetch_related, DB aggregation, composite index."""
from datetime import timedelta
from django.db.models import Count, F, Prefetch, Sum
from django.utils import timezone
from .models import Author, Order, OrderItem

def recent_orders_with_details(limit=50):
    qs=(Order.objects.select_related("customer")
        .prefetch_related(Prefetch("items",queryset=OrderItem.objects.select_related("book")))
        .order_by("-created_at")[:limit])
    return [{"id":o.id,"customer":o.customer.name,"status":o.status,
             "items":[{"title":it.book.title,"quantity":it.quantity,"unit_price":str(it.unit_price)}
                      for it in o.items.all()]} for o in qs]

def author_sales_report():
    qs=(Author.objects.annotate(
            units=Sum("books__order_items__quantity",
                      filter=~models_q_cancelled()),
            revenue=Sum(F("books__order_items__quantity")*F("books__order_items__unit_price"),
                        filter=~models_q_cancelled()))
        .order_by("-revenue"))
    return [{"author":a.name,"units":a.units or 0,"revenue":str(a.revenue or 0)} for a in qs]

def models_q_cancelled():
    from django.db.models import Q
    return Q(books__order_items__order__status="cancelled")

def orders_by_status_since(days=90):
    since=timezone.now()-timedelta(days=days)
    qs=(Order.objects.filter(created_at__gte=since)   # uses (status, -created_at) index on Postgres
        .values("status").annotate(orders=Count("id")).order_by("status"))
    return list(qs)
