"""Kontrol paneli ve islem gecmisi goruntuleri."""
from django.contrib.auth.decorators import login_required
from django.db.models import F
from django.shortcuts import render

from datetime import timedelta

from django.utils import timezone

from factories.models import Factory
from products.models import Product
from inventory.models import StockItem, StockMovement
from orders.models import Order, OrderStatus
from quotes.models import Quote, QuoteStatus
from machines.models import Machine, MachineStatus
from workorders.models import WorkOrder, WorkOrderStatus
from materialrequests.models import MaterialRequest, MaterialRequestStatus

from .models import AuditLog

OPEN_MR_STATUSES = [
    MaterialRequestStatus.WAITING, MaterialRequestStatus.APPROVED,
    MaterialRequestStatus.PARTIAL,
]

OPEN_ORDER_STATUSES = [
    OrderStatus.WAITING, OrderStatus.PLANNED,
    OrderStatus.IN_PRODUCTION, OrderStatus.PARTIAL,
]


def _selected_factory(request, factories):
    """Fabrika filtresi (GET ?fabrika=<id>) secili fabrikayi dondurur."""
    fid = request.GET.get("fabrika")
    if fid:
        for f in factories:
            if str(f.pk) == str(fid):
                return f
    return None


@login_required
def dashboard(request):
    factories = list(request.user.accessible_factories())
    selected = _selected_factory(request, factories)
    factory_ids = [selected.pk] if selected else [f.pk for f in factories]

    # Minimum stok altindaki urunler (sartname 5, 12)
    low_stock = (
        StockItem.objects.filter(warehouse__factory_id__in=factory_ids)
        .select_related("product", "warehouse", "warehouse__factory")
        .filter(product__min_stock__gt=0, quantity__lt=F("product__min_stock"))
        .order_by("quantity")
    )

    # Bugun yapilan uretim/stok girisleri (basit ozet)
    recent_movements = (
        StockMovement.objects.filter(warehouse__factory_id__in=factory_ids)
        .select_related("product", "warehouse", "created_by")
        .order_by("-created_at")[:10]
    )

    # --- Siparis / teklif gostergeleri (sartname 12) ---
    today = timezone.localdate()
    open_orders = Order.objects.filter(status__in=OPEN_ORDER_STATUSES)
    overdue_orders = [o for o in open_orders if o.is_overdue]
    upcoming = open_orders.filter(
        deadline__isnull=False, deadline__gte=today, deadline__lte=today + timedelta(days=7)
    ).select_related("customer").order_by("deadline")[:10]
    pending_quotes = Quote.objects.filter(
        status__in=[QuoteStatus.DRAFT, QuoteStatus.SENT]
    ).count()

    # --- Makine durumu (sartname 12) ---
    machines = Machine.objects.filter(factory_id__in=factory_ids)
    problem_machines = machines.filter(
        status__in=[MachineStatus.FAULTY, MachineStatus.MAINTENANCE]
    ).select_related("factory")

    # --- Devam eden iş emirleri (sartname 12) ---
    active_workorders = WorkOrder.objects.filter(
        factory_id__in=factory_ids, status=WorkOrderStatus.IN_PRODUCTION
    ).select_related("product", "factory", "machine").order_by("deadline")

    # --- Bekleyen malzeme talepleri (sartname 12) ---
    pending_requests = MaterialRequest.objects.filter(
        factory_id__in=factory_ids, status__in=OPEN_MR_STATUSES
    ).select_related("factory", "warehouse", "requester").order_by("request_date")

    context = {
        "factories": factories,
        "selected_factory": selected,
        "kpi": {
            "factory_count": len(factory_ids),
            "product_count": Product.objects.count(),
            "low_stock_count": low_stock.count(),
            "open_orders_count": open_orders.count(),
            "overdue_orders_count": len(overdue_orders),
            "pending_quotes": pending_quotes,
        },
        "low_stock": low_stock[:20],
        "recent_movements": recent_movements,
        "upcoming_orders": upcoming,
        "faulty_machines": machines.filter(status=MachineStatus.FAULTY).count(),
        "maintenance_machines": machines.filter(status=MachineStatus.MAINTENANCE).count(),
        "problem_machines": problem_machines[:10],
        "active_workorders": active_workorders[:10],
        "active_workorder_count": active_workorders.count(),
        "pending_requests": pending_requests[:10],
        "pending_request_count": pending_requests.count(),
    }
    return render(request, "dashboard.html", context)


@login_required
def audit_log_list(request):
    logs = AuditLog.objects.select_related("user").all()
    if not request.user.is_manager:
        logs = logs.filter(user=request.user)
    q = request.GET.get("q", "").strip()
    if q:
        logs = logs.filter(object_repr__icontains=q)
    return render(request, "core/audit_log.html", {"logs": logs[:300], "q": q})
