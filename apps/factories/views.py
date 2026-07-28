"""Fabrika CRUD goruntuleri. Kullanicilar yalniz yetkili fabrikalarini gorur."""
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render

from accounts.decorators import manager_required
from core.models import AuditLog
from core.utils import log_action, model_to_dict_safe

from .forms import FactoryForm
from .models import Factory


@login_required
def factory_list(request):
    factories = request.user.accessible_factories()
    q = request.GET.get("q", "").strip()
    if q:
        factories = factories.filter(Q(name__icontains=q) | Q(code__icontains=q))
    durum = request.GET.get("durum")
    if durum == "aktif":
        factories = factories.filter(is_active=True)
    elif durum == "pasif":
        factories = factories.filter(is_active=False)
    return render(
        request,
        "factories/list.html",
        {"factories": factories.order_by("name"), "q": q, "durum": durum},
    )


@login_required
def factory_detail(request, pk):
    factory = get_object_or_404(Factory, pk=pk)
    if not request.user.can_access_factory(factory):
        raise PermissionDenied("Bu fabrikayı görüntüleme yetkiniz yok.")
    warehouses = factory.warehouses.all()
    return render(
        request,
        "factories/detail.html",
        {"factory": factory, "warehouses": warehouses},
    )


@manager_required
def factory_create(request):
    if request.method == "POST":
        form = FactoryForm(request.POST)
        if form.is_valid():
            factory = form.save()
            log_action(AuditLog.ACTION_CREATE, factory, new_value=model_to_dict_safe(factory))
            messages.success(request, "Fabrika oluşturuldu.")
            return redirect("factories:list")
    else:
        form = FactoryForm()
    return render(request, "factories/form.html", {"form": form, "title": "Yeni Fabrika"})


@manager_required
def factory_update(request, pk):
    factory = get_object_or_404(Factory, pk=pk)
    old = model_to_dict_safe(factory)
    if request.method == "POST":
        form = FactoryForm(request.POST, instance=factory)
        if form.is_valid():
            factory = form.save()
            log_action(
                AuditLog.ACTION_UPDATE, factory,
                old_value=old, new_value=model_to_dict_safe(factory),
            )
            messages.success(request, "Fabrika güncellendi.")
            return redirect("factories:list")
    else:
        form = FactoryForm(instance=factory)
    return render(
        request,
        "factories/form.html",
        {"form": form, "title": f"Fabrika: {factory.name}"},
    )


@manager_required
def factory_delete(request, pk):
    factory = get_object_or_404(Factory, pk=pk)
    if request.method == "POST":
        factory.delete()  # yumusak silme
        log_action(AuditLog.ACTION_DELETE, factory)
        messages.warning(request, "Fabrika pasife alındı (silindi olarak işaretlendi).")
        return redirect("factories:list")
    return render(
        request,
        "confirm_delete.html",
        {"object": factory, "title": "Fabrikayı Sil", "cancel_url": "factories:list"},
    )
