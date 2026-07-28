"""Malzeme talebi goruntuleri."""
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render

from accounts.decorators import role_required
from core.models import AuditLog
from core.utils import log_action

from .forms import MaterialRequestForm, MaterialRequestLineFormSet
from .models import MaterialRequest, MaterialRequestStatus
from .services import fulfill_request

CREATE_ROLES = ("factory_manager", "production_staff")
FULFILL_ROLES = ("factory_manager", "warehouse_staff")
APPROVE_ROLES = ("factory_manager",)


def _visible(user):
    qs = MaterialRequest.objects.filter(
        factory__in=user.accessible_factories()
    ).select_related("factory", "warehouse", "requester", "work_order")
    if user.is_production_staff and not user.is_manager:
        qs = qs.filter(requester=user)
    return qs


@login_required
def request_list(request):
    reqs = _visible(request.user)
    q = request.GET.get("q", "").strip()
    if q:
        reqs = reqs.filter(Q(number__icontains=q) | Q(warehouse__name__icontains=q))
    status = request.GET.get("durum")
    if status:
        reqs = reqs.filter(status=status)
    factory_id = request.GET.get("fabrika")
    if factory_id:
        reqs = reqs.filter(factory_id=factory_id)
    return render(
        request, "materialrequests/list.html",
        {"requests": reqs, "q": q, "status_choices": MaterialRequestStatus.choices,
         "selected_status": status, "factories": request.user.accessible_factories(),
         "selected_factory": factory_id},
    )


@login_required
def request_detail(request, pk):
    mr = get_object_or_404(_visible(request.user), pk=pk)
    return render(request, "materialrequests/detail.html", {"mr": mr})


def _save(request, form, formset):
    with transaction.atomic():
        mr = form.save(commit=False)
        if mr.requester_id is None:
            mr.requester = request.user
        if mr.created_by_id is None:
            mr.created_by = request.user
        mr.save()
        formset.instance = mr
        formset.save()
    return mr


@login_required
@role_required(*CREATE_ROLES)
def request_create(request):
    if request.method == "POST":
        form = MaterialRequestForm(request.POST, user=request.user)
        formset = MaterialRequestLineFormSet(request.POST)
        if form.is_valid() and formset.is_valid():
            mr = _save(request, form, formset)
            log_action(AuditLog.ACTION_CREATE, mr)
            messages.success(request, f"Malzeme talebi oluşturuldu: {mr.number}")
            return redirect("materialrequests:detail", pk=mr.pk)
    else:
        form = MaterialRequestForm(user=request.user)
        formset = MaterialRequestLineFormSet()
    return render(request, "materialrequests/form.html",
                  {"form": form, "formset": formset, "title": "Yeni Malzeme Talebi"})


@login_required
@role_required(*CREATE_ROLES)
def request_update(request, pk):
    mr = get_object_or_404(MaterialRequest, pk=pk)
    if request.method == "POST":
        form = MaterialRequestForm(request.POST, instance=mr, user=request.user)
        formset = MaterialRequestLineFormSet(request.POST, instance=mr)
        if form.is_valid() and formset.is_valid():
            mr = _save(request, form, formset)
            log_action(AuditLog.ACTION_UPDATE, mr)
            messages.success(request, "Malzeme talebi güncellendi.")
            return redirect("materialrequests:detail", pk=mr.pk)
    else:
        form = MaterialRequestForm(instance=mr, user=request.user)
        formset = MaterialRequestLineFormSet(instance=mr)
    return render(request, "materialrequests/form.html",
                  {"form": form, "formset": formset, "title": f"Talep: {mr.number}"})


@login_required
@role_required(*APPROVE_ROLES)
def request_delete(request, pk):
    mr = get_object_or_404(MaterialRequest, pk=pk)
    if request.method == "POST":
        mr.delete()
        log_action(AuditLog.ACTION_DELETE, mr)
        messages.warning(request, "Talep silindi.")
        return redirect("materialrequests:list")
    return render(request, "confirm_delete.html",
                  {"object": mr, "title": "Talebi Sil", "cancel_url": "materialrequests:list"})


@login_required
@role_required(*APPROVE_ROLES)
def request_set_status(request, pk, status):
    mr = get_object_or_404(_visible(request.user), pk=pk)
    allowed = {MaterialRequestStatus.APPROVED, MaterialRequestStatus.REJECTED,
               MaterialRequestStatus.CANCELLED, MaterialRequestStatus.WAITING}
    if status not in allowed:
        messages.error(request, "Bu durum buradan atanamaz.")
        return redirect("materialrequests:detail", pk=pk)
    mr.status = status
    mr.save(update_fields=["status", "updated_at"])
    log_action(AuditLog.ACTION_UPDATE, mr, new_value={"status": status})
    messages.success(request, f"Talep durumu güncellendi: {mr.get_status_display()}")
    return redirect("materialrequests:detail", pk=pk)


@login_required
@role_required(*FULFILL_ROLES)
def request_fulfill(request, pk):
    """Depo personeli talebi karşılar; verilen miktar kadar stok çıkışı olur."""
    mr = get_object_or_404(_visible(request.user), pk=pk)
    if mr.is_closed:
        messages.error(request, "Kapanmış talep karşılanamaz.")
        return redirect("materialrequests:detail", pk=pk)
    if request.method == "POST":
        given = {}
        for line in mr.lines.all():
            raw = request.POST.get(f"given_{line.id}", "").replace(",", ".").strip()
            if raw != "":
                try:
                    given[line.id] = float(raw)
                except ValueError:
                    pass
        try:
            fulfill_request(mr, given, request.user)
        except ValidationError as exc:
            messages.error(request, " ".join(exc.messages))
            return redirect("materialrequests:detail", pk=pk)
        log_action(AuditLog.ACTION_UPDATE, mr, new_value={"fulfilled": True})
        messages.success(request, "Talep karşılandı; stok çıkışı yapıldı.")
    return redirect("materialrequests:detail", pk=pk)
