"""Sevkiyat listesi Excel çıktısı — her ay ayrı sayfa (sipariş/teklif ile aynı stil)."""
from openpyxl import Workbook
from openpyxl.styles import PatternFill
from openpyxl.utils import get_column_letter

from quotes.exports import (
    ALT_ROW, BORDER, CENTER, LEFT, _header_row, _safe_sheet_name, _save,
    _title_block, _total_row, group_by_month, month_label,
)

SHIP_HEADERS = ["Sevkiyat No", "Sipariş No", "Müşteri", "Sevk Tarihi",
                "İrsaliye No", "Araç Plakası", "Şoför", "Durum"]
SHIP_WIDTHS = [18, 22, 28, 14, 16, 16, 20, 16]


def _write_shipments_sheet(ws, shipments, title):
    ncol = len(SHIP_HEADERS)
    for i, w in enumerate(SHIP_WIDTHS, start=1):
        ws.column_dimensions[get_column_letter(i)].width = w
    _title_block(ws, title, ncol)
    hdr = 6
    _header_row(ws, hdr, SHIP_HEADERS)
    r = hdr + 1
    for i, s in enumerate(sorted(shipments, key=lambda x: (x.ship_date, x.id))):
        vals = [
            s.number, s.order.number or str(s.order), s.customer.name,
            s.ship_date.strftime("%d.%m.%Y") if s.ship_date else "—",
            s.waybill_number or "—", s.vehicle_plate or "—",
            s.driver or "—", s.get_status_display(),
        ]
        for j, v in enumerate(vals, start=1):
            c = ws.cell(row=r, column=j, value=v)
            c.border = BORDER
            c.alignment = LEFT if j == 3 else CENTER
        if i % 2 == 1:
            for j in range(1, ncol + 1):
                ws.cell(row=r, column=j).fill = PatternFill("solid", fgColor=ALT_ROW)
        r += 1
    _total_row(ws, r, ncol, f"TOPLAM ({len(shipments)} sevkiyat)")
    ws.freeze_panes = f"A{hdr + 1}"


def shipments_list_xlsx(shipments):
    shipments = list(shipments)
    wb = Workbook()
    ws0 = wb.active               # ilk sayfa: TÜMÜ (bütün sevkiyatlar)
    ws0.title = "TÜMÜ"
    _write_shipments_sheet(ws0, shipments, "SEVKİYAT LİSTESİ — TÜMÜ")
    for (y, m), sh in group_by_month(shipments, lambda s: s.ship_date).items():
        lbl = month_label(y, m)
        _write_shipments_sheet(wb.create_sheet(_safe_sheet_name(lbl)), sh, f"SEVKİYAT LİSTESİ — {lbl}")
    return _save(wb)
