"""Yetki denetimi icin dekoratorler ve mixinler."""
from functools import wraps

from django.contrib import messages
from django.core.exceptions import PermissionDenied
from django.shortcuts import redirect


def role_required(*roles):
    """Belirli rollere sahip kullanicilara izin verir. Yonetici her zaman gecer."""

    def decorator(view_func):
        @wraps(view_func)
        def _wrapped(request, *args, **kwargs):
            user = request.user
            if not user.is_authenticated:
                return redirect("accounts:login")
            if user.is_manager or user.role in roles:
                return view_func(request, *args, **kwargs)
            raise PermissionDenied("Bu işlem için yetkiniz yok.")

        return _wrapped

    return decorator


def manager_required(view_func):
    """Yalnizca yoneticiye izin verir."""

    @wraps(view_func)
    def _wrapped(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect("accounts:login")
        if not request.user.is_manager:
            raise PermissionDenied("Bu işlem yalnızca yönetici tarafından yapılabilir.")
        return view_func(request, *args, **kwargs)

    return _wrapped


class ManagerRequiredMixin:
    """Sinif tabanli goruntuler icin yonetici sarti."""

    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect("accounts:login")
        if not request.user.is_manager:
            messages.error(request, "Bu işlem yalnızca yönetici tarafından yapılabilir.")
            raise PermissionDenied
        return super().dispatch(request, *args, **kwargs)
