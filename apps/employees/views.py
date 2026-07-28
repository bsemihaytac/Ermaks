"""Çalışan yönetimi (liste + tek sayfada ekleme, düzenleme, silme)."""
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render

from accounts.decorators import manager_required
from core.models import AuditLog
from core.utils import log_action

from .forms import EmployeeForm
from .models import Employee


@login_required
@manager_required
def employee_list(request):
    employees = Employee.objects.all()
    q = request.GET.get("q", "").strip()
    if q:
        employees = employees.filter(Q(name__icontains=q) | Q(title__icontains=q))
    if request.method == "POST":
        form = EmployeeForm(request.POST)
        if form.is_valid():
            emp = form.save()
            log_action(AuditLog.ACTION_CREATE, emp)
            messages.success(request, "Çalışan eklendi.")
            return redirect("employees:list")
    else:
        form = EmployeeForm()
    return render(
        request,
        "employees/list.html",
        {"employees": employees, "form": form, "q": q},
    )


@login_required
@manager_required
def employee_update(request, pk):
    employee = get_object_or_404(Employee, pk=pk)
    if request.method == "POST":
        form = EmployeeForm(request.POST, instance=employee)
        if form.is_valid():
            emp = form.save()
            log_action(AuditLog.ACTION_UPDATE, emp)
            messages.success(request, "Çalışan güncellendi.")
            return redirect("employees:list")
    else:
        form = EmployeeForm(instance=employee)
    return render(
        request,
        "employees/form.html",
        {"form": form, "title": f"Çalışan: {employee.name}"},
    )


@login_required
@manager_required
def employee_delete(request, pk):
    employee = get_object_or_404(Employee, pk=pk)
    if request.method == "POST":
        employee.delete()
        log_action(AuditLog.ACTION_DELETE, employee)
        messages.warning(request, "Çalışan pasife alındı.")
        return redirect("employees:list")
    return render(
        request,
        "confirm_delete.html",
        {"object": employee, "title": "Çalışanı Sil", "cancel_url": "employees:list"},
    )
