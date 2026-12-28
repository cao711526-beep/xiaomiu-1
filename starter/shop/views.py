from django.http import JsonResponse
from . import services
def recent_orders(request):
    return JsonResponse({"results":services.recent_orders_with_details(int(request.GET.get("limit",50)))})
def author_sales(request):
    return JsonResponse({"results":services.author_sales_report()})
def status_summary(request):
    return JsonResponse({"results":services.orders_by_status_since(int(request.GET.get("days",90)))})
