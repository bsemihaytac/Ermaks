"""Sablonlara sol menu ve aktif fabrika bilgisini saglar."""


def navigation(request):
    """Sol menu ogeleri. Her oge: (baslik, url_adi, ikon, gerekli_yetki)."""
    user = getattr(request, "user", None)
    is_auth = bool(user and user.is_authenticated)

    menu = [
        {"label": "Ana Sayfa", "url": "core:dashboard", "icon": "house", "ns": "core", "url_name": "dashboard"},
        {"label": "Fabrikalar", "url": "factories:list", "icon": "building", "ns": "factories"},
        {"label": "Depolar", "url": "warehouses:list", "icon": "box-seam", "ns": "warehouses"},
        {"label": "Ürünler", "url": "products:list", "icon": "tags", "ns": "products"},
        {"label": "Stok İşlemleri", "url": "inventory:list", "icon": "arrow-left-right", "ns": "inventory"},
        {"label": "Müşteriler", "url": "customers:list", "icon": "people", "ns": "customers"},
        {"label": "Teklifler", "url": "quotes:list", "icon": "file-earmark-text", "ns": "quotes"},
        {"label": "Siparişler", "url": "orders:list", "icon": "cart", "ns": "orders"},
        {"label": "Makineler", "url": "machines:list", "icon": "gear", "ns": "machines"},
        {"label": "İş Emirleri", "url": "workorders:list", "icon": "clipboard-check", "ns": "workorders"},
        {"label": "Malzeme Talepleri", "url": "materialrequests:list", "icon": "inbox", "ns": "materialrequests"},
        {"label": "Sevkiyatlar", "url": "shipments:list", "icon": "truck", "ns": "shipments"},
        {"label": "Raporlar", "url": "reports:index", "icon": "bar-chart", "ns": "reports"},
    ]

    admin_menu = []
    if is_auth and user.is_manager:
        admin_menu = [
            {"label": "Kullanıcılar", "url": "accounts:user_list", "icon": "person-gear"},
            {"label": "Çalışanlar", "url": "employees:list", "icon": "people-fill"},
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
