"""Siparis goruntuleri."""
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.db.models import Q
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from accounts.decorators import manager_required, role_required
from core.models import AuditLog
from core.utils import log_action

from .exports import orders_list_xlsx

from quotes.models import Quote, QuoteStatus

from .forms import OrderForm, OrderLineFormSet
from .models import Order, OrderLine, OrderStatus

SALES_ROLES = ("factory_manager",)


def _quotes_json():
    """Teklif verisi (yalnız onaylı): Teklif No seçilince müşteri + satırları doldurmak için."""
    data = []
    qs = Quote.objects.filter(status=QuoteStatus.APPROVED).select_related("customer").prefetch_related("lines")
    for q in qs:
        data.append({
            "id": str(q.pk),
            "customer": str(q.customer_id),
            "lines": [{
                "product": str(l.product_id or ""),
                "description": l.description or "",
                "quantity": str(l.quantity),
                "unit": l.unit or "",
            } for l in q.lines.all()],
        })
    return data


@login_required
def order_list(request):
    orders = Order.objects.select_related("customer").all()
    q = request.GET.get("q", "").strip()
    if q:
        orders = orders.filter(Q(number__icontains=q) | Q(customer__name__icontains=q))
    status = request.GET.get("durum")
    if status:
        orders = orders.filter(status=status)
    if request.GET.get("geciken") == "1":
        orders = [o for o in orders if o.is_overdue]
    return render(
        request, "orders/list.html",
        {"orders": orders, "q": q, "status_choices": OrderStatus.choices,
         "selected_status": status, "geciken": request.GET.get("geciken")},
    )


@login_required
def order_detail(request, pk):
    order = get_object_or_404(Order.objects.select_related("customer", "source_quote"), pk=pk)
    return render(request, "orders/detail.html", {"order": order})


@login_required
@manager_required
def export_orders_list(request):
    orders = Order.objects.select_related("customer").prefetch_related("lines").all()
    resp = HttpResponse(
        orders_list_xlsx(orders),
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )
    resp["Content-Disposition"] = 'attachment; filename="Siparis-Listesi.xlsx"'
    return resp


def _save_order(request, form, formset):
    with transaction.atomic():
        order = form.save()
        formset.instance = order
        formset.save()
        # Teklif seçildi ama satır girilmediyse teklif satırlarını kopyala
        if order.source_quote_id and not order.lines.exists():
            for line in order.source_quote.lines.all():
                OrderLine.objects.create(
                    order=order, product=line.product, description=line.description,
                    quantity=line.quantity, unit=line.unit,
                )
    return order


@login_required
@role_required(*SALES_ROLES)
def order_create(request):
    if request.method == "POST":
        form = OrderForm(request.POST)
        formset = OrderLineFormSet(request.POST)
        if form.is_valid() and formset.is_valid():
            order = _save_order(request, form, formset)
            log_action(AuditLog.ACTION_CREATE, order)
            messages.success(request, "Sipariş oluşturuldu.")
            return redirect("orders:detail", pk=order.pk)
    else:
        form = OrderForm(initial={"order_date": timezone.localdate()})
        formset = OrderLineFormSet()
    return render(
        request, "orders/form.html",
        {"form": form, "formset": formset, "title": "Yeni Sipariş",
         "quotes_json": _quotes_json()},
    )


@login_required
@role_required(*SALES_ROLES)
def order_update(request, pk):
    order = get_object_or_404(Order, pk=pk)
    if request.method == "POST":
        form = OrderForm(request.POST, instance=order)
        formset = OrderLineFormSet(request.POST, instance=order)
        if form.is_valid() and formset.is_valid():
            order = _save_order(request, form, formset)
            log_action(AuditLog.ACTION_UPDATE, order)
            messages.success(request, "Sipariş güncellendi.")
            return redirect("orders:detail", pk=order.pk)
    else:
        form = OrderForm(instance=order)
        formset = OrderLineFormSet(instance=order)
    return render(
        request, "orders/form.html",
        {"form": form, "formset": formset, "title": f"Sipariş: {order}",
         "quotes_json": _quotes_json()},
    )


@login_required
@manager_required
def order_delete(request, pk):
    order = get_object_or_404(Order, pk=pk)
    if request.method == "POST":
        order.delete()
        log_action(AuditLog.ACTION_DELETE, order)
        messages.warning(request, "Sipariş silindi.")
        return redirect("orders:list")
    return render(
        request, "confirm_delete.html",
        {"object": order, "title": "Siparişi Sil", "cancel_url": "orders:list"},
    )


@login_required
@role_required(*SALES_ROLES)
def order_set_status(request, pk, status):
    order = get_object_or_404(Order, pk=pk)
    if status not in OrderStatus.values:
        messages.error(request, "Geçersiz durum.")
        return redirect("orders:detail", pk=pk)
    order.status = status
    order.save(update_fields=["status", "updated_at"])
    log_action(AuditLog.ACTION_UPDATE, order, new_value={"status": status})
    messages.success(request, f"Sipariş durumu güncellendi: {order.get_status_display()}")
    return redirect("orders:detail", pk=pk)
