"""Deliberately slow implementations: N+1 queries and Python-side aggregation."""
from datetime import timedelta
from django.utils import timezone
from .models import Author, Order

def recent_orders_with_details(limit=50):
    out=[]
    for order in Order.objects.order_by("-created_at")[:limit]:      # 1 query
        items=[{"title":it.book.title,"quantity":it.quantity,          # +1 per item (book)
                "unit_price":str(it.unit_price)} for it in order.items.all()]  # +1 per order
        out.append({"id":order.id,"customer":order.customer.name,      # +1 per order
                    "status":order.status,"items":items})
    return out

def author_sales_report():
    out=[]
    for author in Author.objects.all():                                # 1 + N queries
        total=0; units=0
        for item in author.books.model.objects.filter(author=author).values_list("id",flat=True):
            pass
        from .models import OrderItem
        for it in OrderItem.objects.filter(book__author=author).exclude(order__status="cancelled"):
            total+=it.quantity*it.unit_price; units+=it.quantity
        out.append({"author":author.name,"units":units,"revenue":str(total)})
    return sorted(out,key=lambda r:-float(r["revenue"]))

def orders_by_status_since(days=90):
    since=timezone.now()-timedelta(days=days)
    counts={}
    for order in Order.objects.filter(created_at__gte=since):          # loads every row
        counts[order.status]=counts.get(order.status,0)+1
    return [{"status":k,"orders":v} for k,v in sorted(counts.items())]
