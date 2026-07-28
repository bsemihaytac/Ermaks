"""Rol tabanli bolum erisim kilidi.

Menuyu gizlemek guvenlik degildir; kullanici adres yazarak da erisebilir.
Bu middleware, istegin URL ad alanina (namespace) gore bolum erisimini ve
disa aktarma (CSV/Excel) yetkisini denetler. Yonetici her zaman gecer.
"""
from django.contrib import messages
from django.shortcuts import redirect

from .permissions import GATED_NS, SECTION_URL, user_can_export, user_can_view


class SectionAccessMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        return self.get_response(request)

    def process_view(self, request, view_func, view_args, view_kwargs):
        resolver = getattr(request, "resolver_match", None)
        if resolver is None:
            return None
        section = GATED_NS.get(resolver.namespace)
        if not section:
            return None  # korumasiz bolum (giris, yonetim, dashboard...)

        user = getattr(request, "user", None)
        if not user or not user.is_authenticated or user.is_manager:
            return None

        if not user_can_view(user, section):
            messages.error(request, "Bu bölüme erişim yetkiniz yok.")
            return redirect("core:dashboard")

        url_name = resolver.url_name or ""
        if "export" in url_name and not user_can_export(user):
            messages.error(request, "Dışa aktarma (CSV/Excel) yetkiniz yok.")
            return redirect(SECTION_URL.get(section, "core:dashboard"))

        return None
