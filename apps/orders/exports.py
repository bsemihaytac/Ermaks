"""Sipariş listesi Excel çıktısı — her ay ayrı sayfa (teklif listesi ile aynı stil)."""
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill
from openpyxl.utils import get_column_letter

from quotes.exports import (
    ALT_ROW, BORDER, CENTER, LEFT, _header_row, _safe_sheet_name, _save,
    _title_block, _total_row, group_by_month, month_label,
)

ORDER_HEADERS = ["Sipariş No", "Müşteri", "Sipariş Tarihi", "Termin", "Tamamlanma", "Durum"]
ORDER_WIDTHS = [24, 30, 15, 14, 14, 16]


def _write_orders_sheet(ws, orders, title):
    ncol = len(ORDER_HEADERS)
    for i, w in enumerate(ORDER_WIDTHS, start=1):
        ws.column_dimensions[get_column_letter(i)].width = w
    _title_block(ws, title, ncol)
    hdr = 6
    _header_row(ws, hdr, ORDER_HEADERS)
    r = hdr + 1
    for i, o in enumerate(sorted(orders, key=lambda x: (x.order_date, x.id))):
        vals = [
            o.number or "—", o.customer.name, o.order_date.strftime("%d.%m.%Y"),
            o.deadline.strftime("%d.%m.%Y") if o.deadline else "—",
            f"%{o.completion_percent}", o.get_status_display(),
        ]
        for j, v in enumerate(vals, start=1):
            c = ws.cell(row=r, column=j, value=v)
            c.border = BORDER
            c.alignment = LEFT if j == 2 else CENTER
        if i % 2 == 1:
            for j in range(1, ncol + 1):
                ws.cell(row=r, column=j).fill = PatternFill("solid", fgColor=ALT_ROW)
        r += 1
    _total_row(ws, r, ncol, f"TOPLAM ({len(orders)} sipariş)")
    ws.freeze_panes = f"A{hdr + 1}"


def orders_list_xlsx(orders):
    orders = list(orders)
    wb = Workbook()
    ws0 = wb.active               # ilk sayfa: TÜMÜ (bütün siparişler)
    ws0.title = "TÜMÜ"
    _write_orders_sheet(ws0, orders, "SİPARİŞ LİSTESİ — TÜMÜ")
    for (y, m), os_ in group_by_month(orders, lambda o: o.order_date).items():
        lbl = month_label(y, m)
        _write_orders_sheet(wb.create_sheet(_safe_sheet_name(lbl)), os_, f"SİPARİŞ LİSTESİ — {lbl}")
    return _save(wb)
