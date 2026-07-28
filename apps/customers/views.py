"""Musteri CRUD goruntuleri."""
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Q
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render

from accounts.decorators import manager_required, role_required
from core.models import AuditLog
from core.utils import log_action, model_to_dict_safe
from quotes.exports import customers_list_xlsx

from .forms import CustomerForm
from .models import Customer

# Musteri/teklif/siparis yonetimi: yonetici ve fabrika sorumlusu
SALES_ROLES = ("factory_manager",)


@login_required
def customer_list(request):
    customers = Customer.objects.all()
    q = request.GET.get("q", "").strip()
    if q:
        customers = customers.filter(
            Q(name__icontains=q) | Q(code__icontains=q) | Q(contact_person__icontains=q)
        )
    return render(request, "customers/list.html", {"customers": customers, "q": q})


@login_required
@manager_required
def export_customers_list(request):
    resp = HttpResponse(
        customers_list_xlsx(Customer.objects.all()),
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )
    resp["Content-Disposition"] = 'attachment; filename="Musteri-Listesi.xlsx"'
    return resp


@login_required
def customer_detail(request, pk):
    customer = get_object_or_404(Customer, pk=pk)
    quotes = customer.quotes.all()[:20]
    orders = customer.orders.all()[:20]
    return render(
        request,
        "customers/detail.html",
        {"customer": customer, "quotes": quotes, "orders": orders},
    )


@login_required
@role_required(*SALES_ROLES)
def customer_create(request):
    if request.method == "POST":
        form = CustomerForm(request.POST)
        if form.is_valid():
            c = form.save()
            log_action(AuditLog.ACTION_CREATE, c, new_value=model_to_dict_safe(c))
            messages.success(request, "Müşteri oluşturuldu.")
            return redirect("customers:list")
    else:
        form = CustomerForm()
    return render(request, "customers/form.html", {"form": form, "title": "Yeni Müşteri"})


@login_required
@role_required(*SALES_ROLES)
def customer_update(request, pk):
    customer = get_object_or_404(Customer, pk=pk)
    old = model_to_dict_safe(customer)
    if request.method == "POST":
        form = CustomerForm(request.POST, instance=customer)
        if form.is_valid():
            c = form.save()
            log_action(AuditLog.ACTION_UPDATE, c, old_value=old, new_value=model_to_dict_safe(c))
            messages.success(request, "Müşteri güncellendi.")
            return redirect("customers:list")
    else:
        form = CustomerForm(instance=customer)
    return render(
        request,
        "customers/form.html",
        {"form": form, "title": f"Müşteri: {customer.name}"},
    )


@login_required
@manager_required
def customer_delete(request, pk):
    customer = get_object_or_404(Customer, pk=pk)
    if request.method == "POST":
        customer.delete()
        log_action(AuditLog.ACTION_DELETE, customer)
        messages.warning(request, "Müşteri pasife alındı.")
        return redirect("customers:list")
    return render(
        request,
        "confirm_delete.html",
        {"object": customer, "title": "Müşteriyi Sil", "cancel_url": "customers:list"},
    )
