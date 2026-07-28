"""İş emri goruntuleri."""
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render

from accounts.decorators import role_required
from core.models import AuditLog
from core.utils import log_action

from .forms import WorkOrderForm, WorkOrderMaterialFormSet
from .models import WorkOrder, WorkOrderStatus
from .services import complete_work_order

MANAGE_ROLES = ("factory_manager",)
PRODUCE_ROLES = ("factory_manager", "production_staff")


def _visible_workorders(user):
    qs = WorkOrder.objects.filter(
        factory__in=user.accessible_factories()
    ).select_related("product", "factory", "machine", "responsible", "source_order")
    # Uretim personeli yalniz kendine verilen is emirlerini gorur (sartname 3)
    if user.is_production_staff and not user.is_manager:
        qs = qs.filter(responsible=user)
    return qs


@login_required
def workorder_list(request):
    workorders = _visible_workorders(request.user)
    q = request.GET.get("q", "").strip()
    if q:
        workorders = workorders.filter(Q(number__icontains=q) | Q(product__name__icontains=q))
    status = request.GET.get("durum")
    if status:
        workorders = workorders.filter(status=status)
    factory_id = request.GET.get("fabrika")
    if factory_id:
        workorders = workorders.filter(factory_id=factory_id)
    return render(
        request, "workorders/list.html",
        {"workorders": workorders, "q": q, "status_choices": WorkOrderStatus.choices,
         "selected_status": status, "factories": request.user.accessible_factories(),
         "selected_factory": factory_id},
    )


@login_required
def workorder_detail(request, pk):
    wo = get_object_or_404(_visible_workorders(request.user), pk=pk)
    return render(request, "workorders/detail.html", {"wo": wo})


def _save_wo(request, form, formset):
    with transaction.atomic():
        wo = form.save(commit=False)
        if wo.created_by_id is None:
            wo.created_by = request.user
        wo.save()
        formset.instance = wo
        formset.save()
    return wo


@login_required
@role_required(*MANAGE_ROLES)
def workorder_create(request):
    if request.method == "POST":
        form = WorkOrderForm(request.POST, user=request.user)
        formset = WorkOrderMaterialFormSet(request.POST)
        if form.is_valid() and formset.is_valid():
            wo = _save_wo(request, form, formset)
            log_action(AuditLog.ACTION_CREATE, wo)
            messages.success(request, f"İş emri oluşturuldu: {wo.number}")
            return redirect("workorders:detail", pk=wo.pk)
    else:
        form = WorkOrderForm(user=request.user)
        formset = WorkOrderMaterialFormSet()
    return render(request, "workorders/form.html",
                  {"form": form, "formset": formset, "title": "Yeni İş Emri"})


@login_required
@role_required(*MANAGE_ROLES)
def workorder_update(request, pk):
    wo = get_object_or_404(WorkOrder, pk=pk)
    if request.method == "POST":
        form = WorkOrderForm(request.POST, instance=wo, user=request.user)
        formset = WorkOrderMaterialFormSet(request.POST, instance=wo)
        if form.is_valid() and formset.is_valid():
            wo = _save_wo(request, form, formset)
            log_action(AuditLog.ACTION_UPDATE, wo)
            messages.success(request, "İş emri güncellendi.")
            return redirect("workorders:detail", pk=wo.pk)
    else:
        form = WorkOrderForm(instance=wo, user=request.user)
        formset = WorkOrderMaterialFormSet(instance=wo)
    return render(request, "workorders/form.html",
                  {"form": form, "formset": formset, "title": f"İş Emri: {wo.number}"})


@login_required
@role_required(*MANAGE_ROLES)
def workorder_delete(request, pk):
    wo = get_object_or_404(WorkOrder, pk=pk)
    if request.method == "POST":
        wo.delete()
        log_action(AuditLog.ACTION_DELETE, wo)
        messages.warning(request, "İş emri silindi.")
        return redirect("workorders:list")
    return render(request, "confirm_delete.html",
                  {"object": wo, "title": "İş Emrini Sil", "cancel_url": "workorders:list"})


@login_required
@role_required(*PRODUCE_ROLES)
def workorder_set_status(request, pk, status):
    wo = get_object_or_404(_visible_workorders(request.user), pk=pk)
    if status not in WorkOrderStatus.values:
        messages.error(request, "Geçersiz durum.")
        return redirect("workorders:detail", pk=pk)

    if status == WorkOrderStatus.COMPLETED:
        try:
            complete_work_order(wo, request.user)
        except ValidationError as exc:
            messages.error(request, " ".join(exc.messages))
            return redirect("workorders:detail", pk=pk)
        log_action(AuditLog.ACTION_UPDATE, wo, new_value={"status": status})
        messages.success(
            request,
            f"İş emri tamamlandı. Mamul stok girişi ve malzeme çıkışı yapıldı.",
        )
        return redirect("workorders:detail", pk=pk)

    wo.status = status
    wo.save(update_fields=["status", "updated_at"])
    log_action(AuditLog.ACTION_UPDATE, wo, new_value={"status": status})
    messages.success(request, f"İş emri durumu güncellendi: {wo.get_status_display()}")
    return redirect("workorders:detail", pk=pk)


@login_required
@role_required(*PRODUCE_ROLES)
def workorder_set_quantity(request, pk):
    """Üretim personeli üretilen miktarı girer (sartname 3)."""
    wo = get_object_or_404(_visible_workorders(request.user), pk=pk)
    if request.method == "POST":
        try:
            qty = float(request.POST.get("produced_quantity", "0").replace(",", "."))
        except ValueError:
            qty = None
        if qty is None or qty < 0:
            messages.error(request, "Geçerli bir miktar girin.")
        else:
            wo.produced_quantity = qty
            wo.save(update_fields=["produced_quantity", "updated_at"])
            log_action(AuditLog.ACTION_UPDATE, wo, new_value={"produced_quantity": qty})
            messages.success(request, "Üretilen miktar güncellendi.")
    return redirect("workorders:detail", pk=pk)
