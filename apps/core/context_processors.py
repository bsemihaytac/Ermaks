"""Sablonlara sol menu ve aktif fabrika bilgisini saglar.

Sol menu, accounts.permissions.SECTIONS'tan uretilir ve kullanicinin
rol yetkilerine gore suzulur (yonetici tumunu gorur).
"""
from accounts.permissions import SECTIONS, user_can_view


def navigation(request):
    """Sol menu ogeleri (yetkiye gore suzulmus) + yonetim menusu."""
    user = getattr(request, "user", None)
    is_auth = bool(user and user.is_authenticated)

    menu = []
    if is_auth:
        for s in SECTIONS:
            if user_can_view(user, s["key"]):
                menu.append({
                    "label": s["label"], "url": s["url"], "icon": s["icon"],
                    "ns": s["ns"], "url_name": s.get("url_name"),
                })

    admin_menu = []
    if is_auth and user.is_manager:
        admin_menu = [
            {"label": "Kullanıcılar", "url": "accounts:user_list", "icon": "person-gear", "ns": "accounts", "url_name": "user_list"},
            {"label": "Çalışanlar", "url": "employees:list", "icon": "people-fill", "ns": "employees"},
            {"label": "Roller & Yetkiler", "url": "accounts:role_permissions", "icon": "shield-lock", "ns": "accounts", "url_name": "role_permissions"},
            {"label": "İşlem Geçmişi", "url": "core:audit_log", "icon": "clock-history", "ns": "core", "url_name": "audit_log"},
            {"label": "Yedekleme", "url": "backups:index", "icon": "hdd", "ns": "backups"},
            {"label": "Sistem Ayarları", "url": None, "icon": "sliders", "soon": True},
        ]

    # Aktif menü öğesini hesapla: url_name verilmişse ona, yoksa namespace'e göre.
    resolver = getattr(request, "resolver_match", None)
    cur_ns = getattr(resolver, "namespace", "") if resolver else ""
    cur_name = getattr(resolver, "url_name", "") if resolver else ""
    for item in menu + admin_menu:
        if item.get("url_name"):
            item["active"] = cur_name == item["url_name"] and cur_ns == item.get("ns", "")
        else:
            item["active"] = bool(item.get("ns")) and cur_ns == item["ns"]

    return {
        "nav_menu": menu,
        "nav_admin_menu": admin_menu,
        "app_name": "ERMAKS ERP",
    }
