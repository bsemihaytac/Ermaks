"""Makine ve bakim/ariza goruntuleri."""
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from accounts.decorators import manager_required, role_required
from core.models import AuditLog
from core.utils import log_action, model_to_dict_safe

from .forms import MachineForm, MaintenanceForm
from .models import Machine, MachineStatus, MaintenanceRecord

FACTORY_ROLES = ("factory_manager",)


def _accessible_machines(user):
    return Machine.objects.filter(
        factory__in=user.accessible_factories()
    ).select_related("factory")


@login_required
def machine_list(request):
    machines = _accessible_machines(request.user)
    q = request.GET.get("q", "").strip()
    if q:
        machines = machines.filter(Q(name__icontains=q) | Q(code__icontains=q) | Q(brand__icontains=q))
    factory_id = request.GET.get("fabrika")
    if factory_id:
        machines = machines.filter(factory_id=factory_id)
    status = request.GET.get("durum")
    if status:
        machines = machines.filter(status=status)
    return render(
        request,
        "machines/list.html",
        {
            "machines": machines,
            "q": q,
            "factories": request.user.accessible_factories(),
            "selected_factory": factory_id,
            "status_choices": MachineStatus.choices,
            "selected_status": status,
        },
    )


@login_required
def machine_detail(request, pk):
    machine = get_object_or_404(_accessible_machines(request.user), pk=pk)
    records = machine.maintenance_records.all()
    return render(
        request,
        "machines/detail.html",
        {"machine": machine, "records": records, "status_choices": MachineStatus.choices,
         "maintenance_form": MaintenanceForm()},
    )


@login_required
@manager_required
def machine_create(request):
    if request.method == "POST":
        form = MachineForm(request.POST, user=request.user)
        if form.is_valid():
            m = form.save()
            log_action(AuditLog.ACTION_CREATE, m, new_value=model_to_dict_safe(m))
            messages.success(request, "Makine eklendi.")
            return redirect("machines:detail", pk=m.pk)
    else:
        form = MachineForm(user=request.user)
    return render(request, "machines/form.html", {"form": form, "title": "Yeni Makine"})


@login_required
@manager_required
def machine_update(request, pk):
    machine = get_object_or_404(Machine, pk=pk)
    old = model_to_dict_safe(machine)
    if request.method == "POST":
        form = MachineForm(request.POST, instance=machine, user=request.user)
        if form.is_valid():
            m = form.save()
            log_action(AuditLog.ACTION_UPDATE, m, old_value=old, new_value=model_to_dict_safe(m))
            messages.success(request, "Makine güncellendi.")
            return redirect("machines:detail", pk=m.pk)
    else:
        form = MachineForm(instance=machine, user=request.user)
    return render(
        request, "machines/form.html",
        {"form": form, "title": f"Makine: {machine.name}"},
    )


@login_required
@manager_required
def machine_delete(request, pk):
    machine = get_object_or_404(Machine, pk=pk)
    if request.method == "POST":
        machine.delete()
        log_action(AuditLog.ACTION_DELETE, machine)
        messages.warning(request, "Makine pasife alındı.")
        return redirect("machines:list")
    return render(
        request, "confirm_delete.html",
        {"object": machine, "title": "Makineyi Sil", "cancel_url": "machines:list"},
    )


@login_required
@role_required(*FACTORY_ROLES)
def machine_set_status(request, pk, status):
    """Fabrika sorumlusu makine durumunu gunceller (sartname 3)."""
    machine = get_object_or_404(_accessible_machines(request.user), pk=pk)
    if status not in MachineStatus.values:
        messages.error(request, "Geçersiz durum.")
        return redirect("machines:detail", pk=pk)
    machine.status = status
    machine.save(update_fields=["status", "updated_at"])
    log_action(AuditLog.ACTION_UPDATE, machine, new_value={"status": status})
    messages.success(request, f"Makine durumu güncellendi: {machine.get_status_display()}")
    return redirect("machines:detail", pk=pk)


@login_required
@role_required(*FACTORY_ROLES)
def maintenance_add(request, pk):
    machine = get_object_or_404(_accessible_machines(request.user), pk=pk)
    if request.method == "POST":
        form = MaintenanceForm(request.POST)
        if form.is_valid():
            rec = form.save(commit=False)
            rec.machine = machine
            rec.created_by = request.user
            if rec.is_done and not rec.completion_date:
                rec.completion_date = timezone.localdate()
            rec.save()
            log_action(AuditLog.ACTION_CREATE, rec)
            messages.success(request, "Bakım/arıza kaydı eklendi.")
            return redirect("machines:detail", pk=pk)
        messages.error(request, "Kayıt eklenemedi, alanları kontrol edin.")
    return redirect("machines:detail", pk=pk)


@login_required
@role_required(*FACTORY_ROLES)
def maintenance_close(request, pk, rec_id):
    rec = get_object_or_404(MaintenanceRecord, pk=rec_id, machine_id=pk)
    if not rec.machine.factory in request.user.accessible_factories():
        raise PermissionDenied
    rec.is_done = True
    rec.completion_date = rec.completion_date or timezone.localdate()
    rec.save(update_fields=["is_done", "completion_date", "updated_at"])
    log_action(AuditLog.ACTION_UPDATE, rec, new_value={"is_done": True})
    messages.success(request, "Kayıt tamamlandı olarak işaretlendi.")
    return redirect("machines:detail", pk=pk)
