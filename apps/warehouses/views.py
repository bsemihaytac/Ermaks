"""Depo CRUD goruntuleri (fabrika yetkisine gore filtrelenir)."""
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render

from accounts.decorators import manager_required
from core.models import AuditLog
from core.utils import log_action, model_to_dict_safe

from .forms import WarehouseForm
from .models import Warehouse


def _accessible_warehouses(user):
    return Warehouse.objects.filter(
        factory__in=user.accessible_factories()
    ).select_related("factory")


@login_required
def warehouse_list(request):
    warehouses = _accessible_warehouses(request.user)
    q = request.GET.get("q", "").strip()
    if q:
        warehouses = warehouses.filter(Q(name__icontains=q) | Q(code__icontains=q))
    factory_id = request.GET.get("fabrika")
    if factory_id:
        warehouses = warehouses.filter(factory_id=factory_id)
    return render(
        request,
        "warehouses/list.html",
        {
            "warehouses": warehouses,
            "q": q,
            "factories": request.user.accessible_factories(),
            "selected_factory": factory_id,
        },
    )


@login_required
def warehouse_detail(request, pk):
    warehouse = get_object_or_404(_accessible_warehouses(request.user), pk=pk)
    stock_items = warehouse.stock_items.select_related("product").order_by("product__name")
    return render(
        request,
        "warehouses/detail.html",
        {"warehouse": warehouse, "stock_items": stock_items},
    )


@manager_required
def warehouse_create(request):
    if request.method == "POST":
        form = WarehouseForm(request.POST, user=request.user)
        if form.is_valid():
            wh = form.save()
            log_action(AuditLog.ACTION_CREATE, wh, new_value=model_to_dict_safe(wh))
            messages.success(request, "Depo oluşturuldu.")
            return redirect("warehouses:list")
    else:
        form = WarehouseForm(user=request.user)
    return render(request, "warehouses/form.html", {"form": form, "title": "Yeni Depo"})


@manager_required
def warehouse_update(request, pk):
    warehouse = get_object_or_404(Warehouse, pk=pk)
    old = model_to_dict_safe(warehouse)
    if request.method == "POST":
        form = WarehouseForm(request.POST, instance=warehouse, user=request.user)
        if form.is_valid():
            wh = form.save()
            log_action(AuditLog.ACTION_UPDATE, wh, old_value=old, new_value=model_to_dict_safe(wh))
            messages.success(request, "Depo güncellendi.")
            return redirect("warehouses:list")
    else:
        form = WarehouseForm(instance=warehouse, user=request.user)
    return render(
        request,
        "warehouses/form.html",
        {"form": form, "title": f"Depo: {warehouse.name}"},
    )


@manager_required
def warehouse_delete(request, pk):
    warehouse = get_object_or_404(Warehouse, pk=pk)
    if request.method == "POST":
        warehouse.delete()
        log_action(AuditLog.ACTION_DELETE, warehouse)
        messages.warning(request, "Depo pasife alındı.")
        return redirect("warehouses:list")
    return render(
        request,
        "confirm_delete.html",
        {"object": warehouse, "title": "Depoyu Sil", "cancel_url": "warehouses:list"},
    )
