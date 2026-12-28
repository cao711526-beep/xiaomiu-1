from django.urls import path
from shop import views
urlpatterns=[
 path("api/recent-orders/",views.recent_orders),
 path("api/author-sales/",views.author_sales),
 path("api/status-summary/",views.status_summary),
]
