"""Rol tabanli menu/erisim yetkileri (ayarlanabilir).

Tek kaynak: SECTIONS. Hem sol menu bu listeden uretilir hem de admin'in
duzenledigi yetki matrisi (RolePermission) bu bolumler uzerinden calisir.
Yonetici (manager) her zaman her seyi gorur ve disa aktarabilir.
"""
from .models import Role

# Siralı bölümler (sol menü + yetki matrisi ortak kaynağı)
SECTIONS = [
    {"key": "dashboard", "label": "Ana Sayfa", "icon": "house", "url": "core:dashboard", "ns": "core", "url_name": "dashboard", "always": True},
    {"key": "factories", "label": "Fabrikalar", "icon": "building", "url": "factories:list", "ns": "factories"},
    {"key": "warehouses", "label": "Depolar", "icon": "box-seam", "url": "warehouses:list", "ns": "warehouses"},
    {"key": "products", "label": "Ürünler", "icon": "tags", "url": "products:list", "ns": "products"},
    {"key": "inventory", "label": "Stok İşlemleri", "icon": "arrow-left-right", "url": "inventory:list", "ns": "inventory"},
    {"key": "customers", "label": "Müşteriler", "icon": "people", "url": "customers:list", "ns": "customers"},
    {"key": "quotes", "label": "Teklifler", "icon": "file-earmark-text", "url": "quotes:list", "ns": "quotes"},
    {"key": "orders", "label": "Siparişler", "icon": "cart", "url": "orders:list", "ns": "orders"},
    {"key": "machines", "label": "Makineler", "icon": "gear", "url": "machines:list", "ns": "machines"},
    {"key": "workorders", "label": "İş Emirleri", "icon": "clipboard-check", "url": "workorders:list", "ns": "workorders"},
    {"key": "materialrequests", "label": "Malzeme Talepleri", "icon": "inbox", "url": "materialrequests:list", "ns": "materialrequests"},
    {"key": "shipments", "label": "Sevkiyatlar", "icon": "truck", "url": "shipments:list", "ns": "shipments"},
    {"key": "reports", "label": "Raporlar", "icon": "bar-chart", "url": "reports:index", "ns": "reports"},
]

ALL_KEYS = [s["key"] for s in SECTIONS]
ALWAYS_KEYS = {s["key"] for s in SECTIONS if s.get("always")}
CONFIGURABLE_SECTIONS = [s for s in SECTIONS if not s.get("always")]
# URL ad alanı (namespace) -> bölüm anahtarı (middleware erişim kilidi için)
GATED_NS = {s["ns"]: s["key"] for s in SECTIONS if not s.get("always")}
# bölüm anahtarı -> ana URL adı (erişim reddinde yönlendirme için)
SECTION_URL = {s["key"]: s["url"] for s in SECTIONS}

# Yönetilebilir roller (yönetici hariç — o her zaman tümünü görür)
MANAGED_ROLES = [Role.FACTORY_MANAGER, Role.WAREHOUSE_STAFF, Role.PRODUCTION_STAFF]

# İlk kurulum / kayıt yoksa varsayılan görünürlük
DEFAULT_ROLE_SECTIONS = {
    Role.FACTORY_MANAGER: {s["key"] for s in CONFIGURABLE_SECTIONS},  # hepsi
    Role.WAREHOUSE_STAFF: {"warehouses", "products", "inventory", "materialrequests", "shipments", "reports"},
    Role.PRODUCTION_STAFF: {"machines", "workorders", "materialrequests"},
}
DEFAULT_CAN_EXPORT = {
    Role.FACTORY_MANAGER: True,
    Role.WAREHOUSE_STAFF: False,
    Role.PRODUCTION_STAFF: False,
}


def _role_config(role):
    """(izinli_bölüm_seti, can_export) — kayıt yoksa varsayılana düşer."""
    from .models import RolePermission
    rp = RolePermission.objects.filter(role=role).first()
    if rp is not None:
        return set(rp.sections or []), bool(rp.can_export)
    return set(DEFAULT_ROLE_SECTIONS.get(role, set())), bool(DEFAULT_CAN_EXPORT.get(role, False))


def _cached(user):
    """Kullanıcının izinli bölümleri + export yetkisini istek başına önbelleğe alır."""
    cached = getattr(user, "_perm_cache", None)
    if cached is not None:
        return cached
    if getattr(user, "is_manager", False):
        result = (set(ALL_KEYS), True)
    else:
        sections, can_export = _role_config(getattr(user, "role", None))
        result = (sections | ALWAYS_KEYS, can_export)
    try:
        user._perm_cache = result
    except Exception:  # AnonymousUser vb.
        pass
    return result


def user_can_view(user, section_key):
    if not getattr(user, "is_authenticated", False):
        return False
    if section_key in ALWAYS_KEYS:
        return True
    return section_key in _cached(user)[0]


def user_can_export(user):
    if not getattr(user, "is_authenticated", False):
        return False
    return _cached(user)[1]
