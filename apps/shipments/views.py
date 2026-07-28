"""Sevkiyat goruntuleri."""
from decimal import Decimal, InvalidOperation

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Q
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render

from accounts.decorators import manager_required, role_required
from core.models import AuditLog
from core.utils import log_action
from orders.models import Order

from .exports import shipments_list_xlsx
from .forms import ShipmentForm
from .models import Shipment, ShipmentStatus
from .services import create_shipment_from_order, post_shipment

MANAGE_ROLES = ("factory_manager",)
SHIP_ROLES = ("factory_manager", "warehouse_staff")


@login_required
def shipment_list(request):
    shipments = Shipment.objects.select_related("order", "customer", "warehouse")
    q = request.GET.get("q", "").strip()
    if q:
        shipments = shipments.filter(
            Q(number__icontains=q) | Q(customer__name__icontains=q)
            | Q(order__number__icontains=q) | Q(waybill_number__icontains=q))
    status = request.GET.get("durum")
    if status:
        shipments = shipments.filter(status=status)
    return render(request, "shipments/list.html",
                  {"shipments": shipments, "q": q, "status_choices": ShipmentStatus.choices,
                   "selected_status": status})


@login_required
def shipment_detail(request, pk):
    shipment = get_object_or_404(
        Shipment.objects.select_related("order", "customer", "warehouse"), pk=pk)
    return render(request, "shipments/detail.html", {"shipment": shipment})


@login_required
@role_required(*MANAGE_ROLES)
def shipment_create(request, order_pk):
    order = get_object_or_404(Order, pk=order_pk)
    shipment = create_shipment_from_order(order, request.user)
    log_action(AuditLog.ACTION_CREATE, shipment)
    messages.success(request, f"Sevkiyat oluşturuldu: {shipment.number}. Araç/depo bilgilerini girin.")
    return redirect("shipments:update", pk=shipment.pk)


@login_required
@role_required(*MANAGE_ROLES)
def shipment_update(request, pk):
    shipment = get_object_or_404(Shipment, pk=pk)
    if request.method == "POST":
        form = ShipmentForm(request.POST, instance=shipment, user=request.user)
        if form.is_valid():
            with transaction.atomic():
                form.save()
                # Sevk edilen miktarları güncelle
                for line in shipment.lines.all():
                    raw = request.POST.get(f"shipped_{line.id}", "").replace(",", ".").strip()
                    if raw != "":
                        try:
                            line.shipped_quantity = Decimal(raw)
                            line.save(update_fields=["shipped_quantity"])
                        except (InvalidOperation, ValueError):
                            pass
            log_action(AuditLog.ACTION_UPDATE, shipment)
            messages.success(request, "Sevkiyat güncellendi.")
            return redirect("shipments:detail", pk=shipment.pk)
    else:
        form = ShipmentForm(instance=shipment, user=request.user)
    return render(request, "shipments/form.html",
                  {"form": form, "shipment": shipment, "title": f"Sevkiyat: {shipment.number}"})


@login_required
@manager_required
def shipment_delete(request, pk):
    shipment = get_object_or_404(Shipment, pk=pk)
    if request.method == "POST":
        shipment.delete()
        log_action(AuditLog.ACTION_DELETE, shipment)
        messages.warning(request, "Sevkiyat silindi.")
        return redirect("shipments:list")
    return render(request, "confirm_delete.html",
                  {"object": shipment, "title": "Sevkiyatı Sil", "cancel_url": "shipments:list"})


@login_required
@manager_required
def export_shipments_list(request):
    shipments = Shipment.objects.select_related("order", "customer", "warehouse").all()
    resp = HttpResponse(
        shipments_list_xlsx(shipments),
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )
    resp["Content-Disposition"] = 'attachment; filename="Sevkiyat-Listesi.xlsx"'
    return resp


@login_required
@role_required(*SHIP_ROLES)
def shipment_post(request, pk):
    """Sevkiyatı gerçekleştirir; mamul stoktan düşülür, sipariş 'Sevk edildi' olur."""
    shipment = get_object_or_404(Shipment, pk=pk)
    if shipment.is_shipped:
        messages.info(request, "Bu sevkiyat zaten sevk edildi.")
        return redirect("shipments:detail", pk=pk)
    try:
        post_shipment(shipment, request.user)
    except ValidationError as exc:
        messages.error(request, " ".join(exc.messages))
        return redirect("shipments:detail", pk=pk)
    log_action(AuditLog.ACTION_UPDATE, shipment, new_value={"status": "shipped"})
    messages.success(request, "Sevkiyat yapıldı; mamul stoktan düşüldü, sipariş 'Sevk edildi'.")
    return redirect("shipments:detail", pk=pk)
