"""Rapor tanımları (şartname 7). Her rapor bir builder fonksiyonudur;
ekranda tablo + Excel çıktısı için aynı (columns, rows, summary) yapısını üretir."""
from django.utils import timezone

from inventory.models import MovementType, StockItem, StockMovement
from machines.models import Machine, MachineStatus, MaintenanceRecord
from materialrequests.models import MaterialRequest, MaterialRequestStatus
from orders.models import Order, OrderStatus
from shipments.models import Shipment, ShipmentStatus
from workorders.models import WorkOrder, WorkOrderStatus


def _fmt(q):
    """Ondalık miktarı gereksiz sıfırlar olmadan yazar."""
    if q is None:
        return "—"
    s = f"{q:.3f}".rstrip("0").rstrip(".")
    return s or "0"


def _d(d):
    return d.strftime("%d.%m.%Y") if d else "—"


def _apply_dates(qs, field, params):
    if params.get("start"):
        qs = qs.filter(**{f"{field}__gte": params["start"]})
    if params.get("end"):
        qs = qs.filter(**{f"{field}__lte": params["end"]})
    return qs


# --------------------------------------------------------------------------- #
#  STOK
# --------------------------------------------------------------------------- #
def build_stock_status(params):
    qs = StockItem.objects.select_related("warehouse__factory", "product").filter(
        product__isnull=False)
    if params.get("warehouse"):
        qs = qs.filter(warehouse_id=params["warehouse"])
    elif params.get("factory"):
        qs = qs.filter(warehouse__factory_id=params["factory"])
    qs = qs.order_by("warehouse__factory__name", "warehouse__name", "product__code")
    rows, critical, total_qty = [], 0, 0
    for it in qs:
        crit = it.is_below_min
        if crit:
            critical += 1
        total_qty += float(it.quantity)
        rows.append([
            it.warehouse.factory.name, it.warehouse.name,
            it.product.code, it.product.name,
            _fmt(it.quantity), it.product.get_unit_display(),
            _fmt(it.product.min_stock), "KRİTİK" if crit else "Normal",
        ])
    return {
        "columns": ["Fabrika", "Depo", "Ürün Kodu", "Ürün Adı", "Miktar",
                    "Birim", "Min. Stok", "Durum"],
        "rows": rows,
        "summary": [("Toplam kalem", len(rows)), ("Kritik stok", critical)],
    }


def build_stock_movements(params):
    qs = StockMovement.objects.select_related("warehouse", "target_warehouse", "product")
    qs = _apply_dates(qs, "created_at__date", params)
    if params.get("warehouse"):
        qs = qs.filter(warehouse_id=params["warehouse"])
    if params.get("status"):
        qs = qs.filter(movement_type=params["status"])
    qs = qs.order_by("-created_at")
    rows = []
    in_total = out_total = 0
    for m in qs:
        if m.movement_type in (MovementType.IN, MovementType.PRODUCTION_IN, MovementType.ADJUST):
            in_total += float(m.quantity)
        elif m.movement_type in (MovementType.OUT, MovementType.PRODUCTION_OUT):
            out_total += float(m.quantity)
        rows.append([
            _d(timezone.localtime(m.created_at).date()), m.number, m.get_movement_type_display(),
            m.product.code if m.product else "—", m.product.name if m.product else "—",
            _fmt(m.quantity), m.unit or (m.product.get_unit_display() if m.product else ""),
            m.warehouse.name if m.warehouse else "—",
            m.target_warehouse.name if m.target_warehouse else "—",
        ])
    return {
        "columns": ["Tarih", "İşlem No", "Tür", "Ürün Kodu", "Ürün Adı",
                    "Miktar", "Birim", "Depo", "Hedef Depo"],
        "rows": rows,
        "summary": [("Hareket sayısı", len(rows)),
                    ("Toplam giriş", _fmt(in_total)), ("Toplam çıkış", _fmt(out_total))],
    }


# --------------------------------------------------------------------------- #
#  SİPARİŞ & ÜRETİM
# --------------------------------------------------------------------------- #
def build_order_status(params):
    qs = Order.objects.select_related("customer")
    qs = _apply_dates(qs, "order_date", params)
    if params.get("status"):
        qs = qs.filter(status=params["status"])
    qs = qs.order_by("-order_date", "-id")
    rows, counts = [], {}
    for o in qs:
        counts[o.get_status_display()] = counts.get(o.get_status_display(), 0) + 1
        rows.append([
            o.number or "—", o.customer.name, _d(o.order_date), _d(o.deadline),
            f"%{o.completion_percent}", o.get_status_display(),
        ])
    summary = [("Toplam sipariş", len(rows))] + [(k, v) for k, v in counts.items()]
    return {
        "columns": ["Sipariş No", "Müşteri", "Sipariş Tarihi", "Termin", "Tamamlanma", "Durum"],
        "rows": rows, "summary": summary,
    }


def build_overdue_orders(params):
    today = timezone.localdate()
    open_statuses = [OrderStatus.WAITING, OrderStatus.PLANNED,
                     OrderStatus.IN_PRODUCTION, OrderStatus.PARTIAL]
    qs = Order.objects.select_related("customer").filter(
        deadline__isnull=False, deadline__lt=today, status__in=open_statuses
    ).order_by("deadline")
    rows = []
    for o in qs:
        gecikme = (today - o.deadline).days
        rows.append([
            o.number or "—", o.customer.name, _d(o.order_date), _d(o.deadline),
            f"{gecikme} gün", f"%{o.completion_percent}", o.get_status_display(),
        ])
    return {
        "columns": ["Sipariş No", "Müşteri", "Sipariş Tarihi", "Termin",
                    "Gecikme", "Tamamlanma", "Durum"],
        "rows": rows,
        "summary": [("Geciken sipariş", len(rows))],
    }


def build_work_orders(params):
    qs = WorkOrder.objects.select_related("product", "factory", "machine")
    qs = _apply_dates(qs, "created_at__date", params)
    if params.get("factory"):
        qs = qs.filter(factory_id=params["factory"])
    if params.get("status"):
        qs = qs.filter(status=params["status"])
    qs = qs.order_by("-created_at", "-id")
    rows, planned_total, produced_total = [], 0, 0
    for w in qs:
        planned_total += float(w.planned_quantity)
        produced_total += float(w.produced_quantity)
        rows.append([
            w.number, w.product.name if w.product else "—",
            _fmt(w.planned_quantity), _fmt(w.produced_quantity),
            w.factory.name if w.factory else "—",
            w.machine.name if w.machine else "—",
            _d(w.start_date), _d(w.deadline), w.get_status_display(),
        ])
    return {
        "columns": ["İş Emri No", "Ürün", "Planlanan", "Üretilen", "Fabrika",
                    "Makine", "Başlangıç", "Termin", "Durum"],
        "rows": rows,
        "summary": [("Toplam iş emri", len(rows)),
                    ("Planlanan", _fmt(planned_total)), ("Üretilen", _fmt(produced_total))],
    }


def build_material_requests(params):
    qs = MaterialRequest.objects.select_related("factory", "warehouse", "work_order")
    qs = _apply_dates(qs, "request_date", params)
    if params.get("factory"):
        qs = qs.filter(factory_id=params["factory"])
    if params.get("status"):
        qs = qs.filter(status=params["status"])
    qs = qs.order_by("-request_date", "-id")
    rows = []
    for r in qs:
        rows.append([
            r.number, _d(r.request_date),
            r.work_order.number if r.work_order else "—",
            r.factory.name if r.factory else "—",
            r.warehouse.name if r.warehouse else "—",
            r.get_status_display(),
        ])
    return {
        "columns": ["Talep No", "Talep Tarihi", "İş Emri", "Fabrika", "Depo", "Durum"],
        "rows": rows,
        "summary": [("Toplam talep", len(rows))],
    }


# --------------------------------------------------------------------------- #
#  MAKİNE & BAKIM
# --------------------------------------------------------------------------- #
def build_machine_status(params):
    qs = Machine.objects.select_related("factory")
    if params.get("factory"):
        qs = qs.filter(factory_id=params["factory"])
    if params.get("status"):
        qs = qs.filter(status=params["status"])
    qs = qs.order_by("factory__name", "code")
    rows, counts = [], {}
    for m in qs:
        counts[m.get_status_display()] = counts.get(m.get_status_display(), 0) + 1
        marka = " ".join(x for x in [m.brand, m.model] if x) or "—"
        rows.append([
            m.code, m.name, m.factory.name if m.factory else "—",
            m.get_machine_type_display(), marka, m.get_status_display(),
        ])
    summary = [("Toplam makine", len(rows))] + [(k, v) for k, v in counts.items()]
    return {
        "columns": ["Makine Kodu", "Makine Adı", "Fabrika", "Tür", "Marka / Model", "Durum"],
        "rows": rows, "summary": summary,
    }


def build_maintenance(params):
    qs = MaintenanceRecord.objects.select_related("machine", "machine__factory")
    qs = _apply_dates(qs, "date", params)
    if params.get("status"):
        qs = qs.filter(record_type=params["status"])
    qs = qs.order_by("-date", "-id")
    rows, faults, done = [], 0, 0
    for r in qs:
        if r.record_type == MaintenanceRecord.TYPE_FAULT:
            faults += 1
        if r.is_done:
            done += 1
        rows.append([
            _d(r.date), r.machine.name, r.get_record_type_display(),
            (r.description[:60] + "…") if len(r.description) > 60 else r.description,
            r.performed_by or "—", "Tamamlandı" if r.is_done else "Açık",
        ])
    return {
        "columns": ["Tarih", "Makine", "Tür", "Açıklama", "Yapan", "Durum"],
        "rows": rows,
        "summary": [("Toplam kayıt", len(rows)), ("Arıza", faults), ("Tamamlanan", done)],
    }


# --------------------------------------------------------------------------- #
#  SEVKİYAT
# --------------------------------------------------------------------------- #
def build_shipments(params):
    qs = Shipment.objects.select_related("order", "customer", "warehouse")
    qs = _apply_dates(qs, "ship_date", params)
    if params.get("status"):
        qs = qs.filter(status=params["status"])
    qs = qs.order_by("-ship_date", "-id")
    rows = []
    for s in qs:
        rows.append([
            s.number, s.order.number or str(s.order), s.customer.name,
            _d(s.ship_date), s.waybill_number or "—",
            s.vehicle_plate or "—", s.get_status_display(),
        ])
    return {
        "columns": ["Sevkiyat No", "Sipariş No", "Müşteri", "Sevk Tarihi",
                    "İrsaliye No", "Araç Plakası", "Durum"],
        "rows": rows,
        "summary": [("Toplam sevkiyat", len(rows))],
    }


# --------------------------------------------------------------------------- #
#  KAYIT DEFTERİ
# --------------------------------------------------------------------------- #
REPORTS = [
    {"slug": "stok-durumu", "title": "Stok Durum Raporu", "category": "Stok",
     "icon": "bi-box-seam", "desc": "Fabrika/depo bazında güncel stok ve kritik seviyeler.",
     "filters": ["factory", "warehouse"], "build": build_stock_status},
    {"slug": "stok-hareketleri", "title": "Stok Hareket Raporu", "category": "Stok",
     "icon": "bi-arrow-left-right", "desc": "Tarih aralığında giriş/çıkış hareketleri.",
     "filters": ["date_range", "warehouse", "status"],
     "status_label": "Hareket Türü", "status_choices": MovementType.choices,
     "build": build_stock_movements},
    {"slug": "siparis-durum", "title": "Sipariş Durum Raporu", "category": "Sipariş & Üretim",
     "icon": "bi-cart-check", "desc": "Siparişlerin durum ve tamamlanma özeti.",
     "filters": ["date_range", "status"],
     "status_choices": OrderStatus.choices, "build": build_order_status},
    {"slug": "geciken-siparisler", "title": "Geciken Siparişler", "category": "Sipariş & Üretim",
     "icon": "bi-clock-history", "desc": "Termin tarihi geçmiş, henüz kapanmamış siparişler.",
     "filters": [], "build": build_overdue_orders},
    {"slug": "is-emirleri", "title": "İş Emri / Üretim Raporu", "category": "Sipariş & Üretim",
     "icon": "bi-clipboard-check", "desc": "İş emirleri, planlanan ve üretilen miktarlar.",
     "filters": ["date_range", "factory", "status"],
     "status_choices": WorkOrderStatus.choices, "build": build_work_orders},
    {"slug": "malzeme-talep", "title": "Malzeme Talep Raporu", "category": "Sipariş & Üretim",
     "icon": "bi-inboxes", "desc": "Malzeme talepleri ve karşılanma durumu.",
     "filters": ["date_range", "factory", "status"],
     "status_choices": MaterialRequestStatus.choices, "build": build_material_requests},
    {"slug": "makine-durum", "title": "Makine Durum Raporu", "category": "Makine & Bakım",
     "icon": "bi-gear-wide-connected", "desc": "Makinelerin anlık çalışma durumu.",
     "filters": ["factory", "status"],
     "status_choices": MachineStatus.choices, "build": build_machine_status},
    {"slug": "bakim-ariza", "title": "Bakım / Arıza Raporu", "category": "Makine & Bakım",
     "icon": "bi-tools", "desc": "Tarih aralığında bakım ve arıza kayıtları.",
     "filters": ["date_range", "status"],
     "status_label": "Kayıt Türü", "status_choices": MaintenanceRecord.TYPE_CHOICES,
     "build": build_maintenance},
    {"slug": "sevkiyat", "title": "Sevkiyat Raporu", "category": "Sevkiyat",
     "icon": "bi-truck", "desc": "Tarih aralığında yapılan sevkiyatlar.",
     "filters": ["date_range", "status"],
     "status_choices": ShipmentStatus.choices, "build": build_shipments},
]

REPORTS_BY_SLUG = {r["slug"]: r for r in REPORTS}


def report_categories():
    """Raporları kategoriye göre gruplayıp sıralı döndürür."""
    order = ["Stok", "Sipariş & Üretim", "Makine & Bakım", "Sevkiyat"]
    grouped = {c: [] for c in order}
    for r in REPORTS:
        grouped.setdefault(r["category"], []).append(r)
    return [(c, grouped[c]) for c in order if grouped.get(c)]
