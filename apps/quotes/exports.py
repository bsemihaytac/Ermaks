"""Teklif Excel çıktıları (openpyxl):

- Teklif listesi        → her ay ayrı sayfa (sekme), sayfada sadece o ayın teklifleri
- TEKLİF PERFORMANS FORMU→ her ay ayrı sayfa, çalışan bazlı (o ay)
- TEKLİF VERİ ANALİZ FORMU→ tek sayfa aylık özet (yıl geneli)
- Müşteri listesi        → tek sayfa

Veriler sistemdeki tekliflerden hesaplanır.
"""
import io
import os
import re
from collections import OrderedDict
from decimal import Decimal

from django.conf import settings
from django.utils import timezone
from openpyxl import Workbook
from openpyxl.drawing.image import Image as XLImage
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

from employees.models import Employee
from .models import Quote, QuoteStatus

LOGO_PATH = os.path.join(settings.BASE_DIR, "static", "img", "ermaks-logo.png")

HDR_BLUE = "1F4E79"
DARK_BLUE = "1F3864"
ALT_ROW = "EDEDF7"
WHITE = "FFFFFF"

_thin = Side(style="thin", color="BFBFBF")
BORDER = Border(left=_thin, right=_thin, top=_thin, bottom=_thin)
CENTER = Alignment(horizontal="center", vertical="center", wrap_text=True)
LEFT = Alignment(horizontal="left", vertical="center", wrap_text=True)
RIGHT = Alignment(horizontal="right", vertical="center")

MONTHS = ["OCAK", "ŞUBAT", "MART", "NİSAN", "MAYIS", "HAZİRAN",
          "TEMMUZ", "AĞUSTOS", "EYLÜL", "EKİM", "KASIM", "ARALIK"]

SENT_STATUSES = [QuoteStatus.SENT, QuoteStatus.APPROVED, QuoteStatus.REJECTED]
MONEY_FMT = "#,##0.00 ₺"


def _save(wb):
    buf = io.BytesIO()
    wb.save(buf)
    buf.seek(0)
    return buf.read()


def _safe_sheet_name(name):
    name = re.sub(r"[\\/?*\[\]:]", " ", name)
    return name[:31]


def month_label(year, month):
    return f"{MONTHS[month - 1]} {year}"


def group_by_month(items, keyfn):
    """Öğeleri (yıl, ay)'a göre gruplar; ay sırasına göre döner."""
    groups = {}
    for it in items:
        d = keyfn(it)
        if not d:
            continue
        groups.setdefault((d.year, d.month), []).append(it)
    return OrderedDict(sorted(groups.items()))


def _title_block(ws, title, last_col, doc_no="F82"):
    last_col_letter = get_column_letter(last_col)
    if os.path.exists(LOGO_PATH):
        try:
            img = XLImage(LOGO_PATH)
            img.width, img.height = 150, 39
            ws.add_image(img, "A1")
        except Exception:
            pass
    for rr in (1, 2, 3, 4):
        ws.row_dimensions[rr].height = 19
    ws.merge_cells(start_row=1, start_column=2, end_row=4, end_column=last_col - 2)
    tcell = ws.cell(row=1, column=2, value=title)
    tcell.font = Font(bold=True, size=18)
    tcell.alignment = CENTER
    box = [("Doküman No", doc_no), ("Yayın Tarihi", "21/04/2025"),
           ("Revizyon No", "0"), ("Revizyon Tarihi", "0")]
    c1 = last_col - 1
    for i, (k, v) in enumerate(box):
        kc = ws.cell(row=1 + i, column=c1, value=k)
        kc.font = Font(bold=True, size=9); kc.border = BORDER; kc.alignment = LEFT
        vc = ws.cell(row=1 + i, column=last_col, value=v)
        vc.font = Font(size=9); vc.border = BORDER; vc.alignment = LEFT


def _header_row(ws, row, headers):
    for j, h in enumerate(headers, start=1):
        c = ws.cell(row=row, column=j, value=h)
        c.fill = PatternFill("solid", fgColor=HDR_BLUE)
        c.font = Font(bold=True, color=WHITE, size=10)
        c.alignment = CENTER
        c.border = BORDER
    ws.row_dimensions[row].height = 42


def _total_row(ws, r, ncol, label, money_col=None, money_val=None):
    ws.merge_cells(start_row=r, start_column=1, end_row=r,
                   end_column=(money_col - 1) if money_col else ncol)
    ct = ws.cell(row=r, column=1, value=label)
    ct.font = Font(bold=True, color=WHITE, size=10)
    ct.alignment = LEFT
    if money_col:
        cv = ws.cell(row=r, column=money_col, value=float(money_val))
        cv.number_format = MONEY_FMT
        cv.font = Font(bold=True, color=WHITE, size=10)
        cv.alignment = RIGHT
    for j in range(1, ncol + 1):
        cell = ws.cell(row=r, column=j)
        cell.fill = PatternFill("solid", fgColor=DARK_BLUE)
        cell.border = BORDER
    ws.row_dimensions[r].height = 22


# ---------------------------------------------------------------------------
# Teklif listesi (aylık sayfalar)
# ---------------------------------------------------------------------------
QUOTE_HEADERS = ["Teklif No", "Müşteri", "Tarih", "Tutar", "Durum", "Teklif Veren"]
QUOTE_WIDTHS = [22, 32, 13, 18, 16, 24]


def _write_quotes_sheet(ws, quotes, title):
    ncol = len(QUOTE_HEADERS)
    for i, w in enumerate(QUOTE_WIDTHS, start=1):
        ws.column_dimensions[get_column_letter(i)].width = w
    _title_block(ws, title, ncol)
    hdr = 6
    _header_row(ws, hdr, QUOTE_HEADERS)
    r = hdr + 1
    total = Decimal("0")
    for i, q in enumerate(sorted(quotes, key=lambda x: (x.quote_date, x.id))):
        t = q.grand_total
        vals = [q.number, q.customer.name, q.quote_date.strftime("%d.%m.%Y"),
                float(t), q.get_status_display(),
                q.salesperson.name if q.salesperson else ""]
        for j, v in enumerate(vals, start=1):
            c = ws.cell(row=r, column=j, value=v)
            c.border = BORDER
            c.alignment = RIGHT if j == 4 else (LEFT if j in (2, 6) else CENTER)
            if j == 4:
                c.number_format = MONEY_FMT
        if i % 2 == 1:
            for j in range(1, ncol + 1):
                ws.cell(row=r, column=j).fill = PatternFill("solid", fgColor=ALT_ROW)
        r += 1
        total += t
    _total_row(ws, r, ncol, f"TOPLAM ({len(quotes)} teklif)", money_col=4, money_val=total)
    ws.freeze_panes = f"A{hdr + 1}"


def quotes_list_xlsx(quotes):
    quotes = list(quotes)
    wb = Workbook()
    ws0 = wb.active               # ilk sayfa: TÜMÜ (bütün teklifler)
    ws0.title = "TÜMÜ"
    _write_quotes_sheet(ws0, quotes, "TEKLİF LİSTESİ — TÜMÜ")
    for (y, m), qs in group_by_month(quotes, lambda q: q.quote_date).items():
        lbl = month_label(y, m)
        _write_quotes_sheet(wb.create_sheet(_safe_sheet_name(lbl)), qs, f"TEKLİF LİSTESİ — {lbl}")
    return _save(wb)


# ---------------------------------------------------------------------------
# Teklif Performans Formu (aylık sayfalar, çalışan bazlı)
# ---------------------------------------------------------------------------
PERF_HEADERS = [
    "SORUMLU KİŞİ", "ÇALIŞMA YAPILAN\nTEKLİF SAYISI", "TEKLİF VERİLMEYEN\nİŞ SAYISI",
    "GÖNDERİLEN TEKLİF\nSAYISI", "HAZIRLANAN TEKLİFİN\nSİPARİŞE DÖNME SAYISI",
    "HAZIRLANAN TEKLİFİN\nSİPARİŞE DÖNME YÜZDESİ",
]
PERF_WIDTHS = [24, 20, 20, 20, 24, 26]


def _salesperson_rows(year=None, month=None):
    rows = []
    for emp in Employee.objects.filter(is_active=True):
        qs = Quote.objects.filter(salesperson=emp)
        if year:
            qs = qs.filter(quote_date__year=year)
        if month:
            qs = qs.filter(quote_date__month=month)
        total = qs.count()
        sent = qs.filter(status__in=SENT_STATUSES).count()
        converted = qs.filter(orders__isnull=False).distinct().count()
        pct = round(converted / total * 100, 1) if total else None
        rows.append([emp.name, total, None, sent, converted, pct])
    return rows


def _write_perf_sheet(ws, rows, title):
    ncol = len(PERF_HEADERS)
    for i, w in enumerate(PERF_WIDTHS, start=1):
        ws.column_dimensions[get_column_letter(i)].width = w
    _title_block(ws, title, ncol)
    hdr = 6
    _header_row(ws, hdr, PERF_HEADERS)
    r = hdr + 1
    tot = [0, 0, 0, 0]
    for row in rows:
        for j, v in enumerate(row, start=1):
            c = ws.cell(row=r, column=j, value=v)
            c.border = BORDER
            c.alignment = LEFT if j == 1 else CENTER
            if j == 6 and v is not None:
                c.value = v / 100
                c.number_format = "0.0%"
        ws.row_dimensions[r].height = 28
        for k, idx in enumerate((1, 2, 3, 4)):
            tot[k] += row[idx] or 0
        r += 1
    twork, tconv = tot[0], tot[3]
    tvals = ["TOPLAM", tot[0], tot[1], tot[2], tot[3], (tconv / twork) if twork else None]
    for j, v in enumerate(tvals, start=1):
        c = ws.cell(row=r, column=j, value=v)
        c.fill = PatternFill("solid", fgColor=DARK_BLUE)
        c.font = Font(bold=True, color=WHITE, size=10)
        c.alignment = LEFT if j == 1 else CENTER
        c.border = BORDER
        if j == 6 and v is not None:
            c.number_format = "0.0%"
    ws.row_dimensions[r].height = 24


def performance_form_xlsx():
    wb = Workbook()
    ws0 = wb.active               # ilk sayfa: TÜMÜ (tüm zamanlar)
    ws0.title = "TÜMÜ"
    _write_perf_sheet(ws0, _salesperson_rows(), "TEKLİF PERFORMANS FORMU — TÜMÜ")
    dates = Quote.objects.values_list("quote_date", flat=True)
    months = sorted({(d.year, d.month) for d in dates if d})
    for (y, m) in months:
        lbl = month_label(y, m)
        _write_perf_sheet(wb.create_sheet(_safe_sheet_name(lbl)),
                          _salesperson_rows(y, m), f"TEKLİF PERFORMANS FORMU — {lbl}")
    return _save(wb)


# ---------------------------------------------------------------------------
# Teklif Veri Analiz Formu (tek sayfa, yıl geneli aylık özet)
# ---------------------------------------------------------------------------
def monthly_analysis_xlsx(year=None):
    if year is None:
        year = timezone.localdate().year
    wb = Workbook()
    ws = wb.active
    ws.title = _safe_sheet_name(f"{year} Veri Analizi")
    headers = [f"{year} AYLAR", "ÇALIŞMA YAPILAN\nTEKLİF SAYISI", "TEKLİF VERİLMEYEN\nİŞ SAYISI",
               "GÖNDERİLEN TEKLİF\nSAYISI", "HAZIRLANAN TEKLİFİN\nSİPARİŞE DÖNME SAYISI", "SİPARİŞ ORANI"]
    for i, w in enumerate([16, 20, 20, 20, 24, 16], start=1):
        ws.column_dimensions[get_column_letter(i)].width = w
    _title_block(ws, "TEKLİF VERİ ANALİZ FORMU", len(headers))
    hdr = 6
    _header_row(ws, hdr, headers)
    r = hdr + 1
    tot = [0, 0, 0]
    for m, name in enumerate(MONTHS, start=1):
        qs = Quote.objects.filter(quote_date__year=year, quote_date__month=m)
        total = qs.count()
        sent = qs.filter(status__in=SENT_STATUSES).count()
        converted = qs.filter(orders__isnull=False).distinct().count()
        pct = (converted / total) if total else None
        vals = [name, total, None, sent, converted, pct]
        for j, v in enumerate(vals, start=1):
            c = ws.cell(row=r, column=j, value=v)
            c.border = BORDER
            c.alignment = LEFT if j == 1 else CENTER
            if j == 6 and v is not None:
                c.number_format = "0.0%"
        if (r - hdr) % 2 == 0:
            for j in range(2, len(headers) + 1):
                ws.cell(row=r, column=j).fill = PatternFill("solid", fgColor=ALT_ROW)
        ws.row_dimensions[r].height = 22
        tot[0] += total; tot[1] += sent; tot[2] += converted
        r += 1
    tvals = ["TOPLAM", tot[0], None, tot[1], tot[2], (tot[2] / tot[0]) if tot[0] else None]
    for j, v in enumerate(tvals, start=1):
        c = ws.cell(row=r, column=j, value=v)
        c.fill = PatternFill("solid", fgColor=DARK_BLUE)
        c.font = Font(bold=True, color=WHITE, size=10)
        c.alignment = LEFT if j == 1 else CENTER
        c.border = BORDER
        if j == 6 and v is not None:
            c.number_format = "0.0%"
    return _save(wb)


# ---------------------------------------------------------------------------
# Müşteri listesi (tek sayfa)
# ---------------------------------------------------------------------------
def customers_list_xlsx(customers):
    wb = Workbook()
    ws = wb.active
    ws.title = "Müşteriler"
    headers = ["Müşteri Kodu", "Firma Adı", "Yetkili", "Telefon", "E-posta",
               "Vergi Dairesi", "Vergi No", "Durum"]
    for i, w in enumerate([16, 32, 22, 16, 26, 18, 16, 12], start=1):
        ws.column_dimensions[get_column_letter(i)].width = w
    _title_block(ws, "MÜŞTERİ LİSTESİ", len(headers))
    hdr = 6
    _header_row(ws, hdr, headers)
    r = hdr + 1
    for i, c in enumerate(customers):
        vals = [c.code, c.name, c.contact_person, c.phone, c.email,
                c.tax_office, c.tax_number, "Aktif" if c.is_active else "Pasif"]
        for j, v in enumerate(vals, start=1):
            cell = ws.cell(row=r, column=j, value=v)
            cell.border = BORDER
            cell.alignment = LEFT if j in (2, 5, 6) else CENTER
        if i % 2 == 1:
            for j in range(1, len(headers) + 1):
                ws.cell(row=r, column=j).fill = PatternFill("solid", fgColor=ALT_ROW)
        r += 1
    _total_row(ws, r, len(headers), f"TOPLAM ({len(customers)} müşteri)")
    ws.freeze_panes = f"A{hdr + 1}"
    return _save(wb)
