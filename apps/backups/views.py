"""Yedekleme görüntüleri (şartname 12) — yalnızca yönetici."""
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import FileResponse, Http404
from django.shortcuts import redirect, render
from django.views.decorators.http import require_POST

from accounts.decorators import manager_required
from core.models import AuditLog
from core.utils import log_system_action

from . import services


@login_required
@manager_required
def backup_index(request):
    return render(request, "backups/index.html", {
        "backups": services.list_backups(),
        "retention": services.RETENTION_DAYS,
    })


@login_required
@manager_required
@require_POST
def backup_create(request):
    try:
        path = services.create_backup(kind="manual")
        removed = services.prune_backups()
        log_system_action(AuditLog.ACTION_CREATE, "Yedekleme", path.name,
                          new_value={"backup": path.name})
        msg = f"Yedek alındı: {path.name}"
        if removed:
            msg += f" ({len(removed)} eski yedek silindi)"
        messages.success(request, msg)
    except Exception as exc:  # noqa: BLE001
        messages.error(request, f"Yedek alınamadı: {exc}")
    return redirect("backups:index")


@login_required
@manager_required
def backup_download(request, name):
    try:
        path = services.backup_path(name)
    except (ValueError, FileNotFoundError):
        raise Http404("Yedek bulunamadı.")
    return FileResponse(open(path, "rb"), as_attachment=True, filename=path.name)


@login_required
@manager_required
@require_POST
def backup_delete(request, name):
    try:
        services.delete_backup(name)
        messages.warning(request, f"Yedek silindi: {name}")
    except (ValueError, FileNotFoundError):
        messages.error(request, "Yedek bulunamadı.")
    return redirect("backups:index")


@login_required
@manager_required
@require_POST
def backup_restore(request, name):
    try:
        safety = services.restore_backup(name)
        log_system_action(AuditLog.ACTION_UPDATE, "Yedekleme", f"Geri yükleme: {name}",
                          new_value={"restored": name, "safety": safety.name})
        messages.success(
            request,
            f"Geri yükleme tamamlandı: {name}. "
            f"İşlem öncesi güvenlik yedeği: {safety.name}. "
            "Değişikliklerin görünmesi için tekrar giriş yapmanız gerekebilir.")
    except (ValueError, FileNotFoundError):
        messages.error(request, "Yedek bulunamadı.")
    except Exception as exc:  # noqa: BLE001
        messages.error(request, f"Geri yükleme başarısız: {exc}")
    return redirect("backups:index")
