"""Rapor Excel çıktısı — teklif/sipariş listeleriyle aynı kurumsal stil."""
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill
from openpyxl.utils import get_column_letter

from quotes.exports import (
    ALT_ROW, BORDER, CENTER, DARK_BLUE, LEFT, _header_row, _save, _title_block,
)


def report_to_xlsx(title, columns, rows, summary=None, subtitle=None):
    wb = Workbook()
    ws = wb.active
    ws.title = "Rapor"
    ncol = len(columns)

    # Sütun genişlikleri (içeriğe göre kabaca)
    for i in range(1, ncol + 1):
        maxlen = len(str(columns[i - 1]))
        for row in rows:
            if i - 1 < len(row):
                maxlen = max(maxlen, len(str(row[i - 1])))
        ws.column_dimensions[get_column_letter(i)].width = min(max(maxlen + 3, 12), 45)

    _title_block(ws, title, ncol)
    hdr = 6
    if subtitle:
        c = ws.cell(row=4, column=1, value=subtitle)
        c.font = Font(name="Calibri", size=9, italic=True, color="666666")
        ws.merge_cells(start_row=4, start_column=1, end_row=4, end_column=ncol)

    _header_row(ws, hdr, columns)
    r = hdr + 1
    for i, row in enumerate(rows):
        for j, val in enumerate(row, start=1):
            c = ws.cell(row=r, column=j, value=val)
            c.border = BORDER
            c.alignment = LEFT if j == 1 else CENTER
        if i % 2 == 1:
            for j in range(1, ncol + 1):
                ws.cell(row=r, column=j).fill = PatternFill("solid", fgColor=ALT_ROW)
        r += 1

    if not rows:
        c = ws.cell(row=r, column=1, value="Kayıt bulunamadı.")
        ws.merge_cells(start_row=r, start_column=1, end_row=r, end_column=ncol)
        c.alignment = CENTER
        r += 1

    # Özet bloğu
    if summary:
        r += 1
        c = ws.cell(row=r, column=1, value="ÖZET")
        c.font = Font(name="Calibri", size=10, bold=True, color="FFFFFF")
        c.fill = PatternFill("solid", fgColor=DARK_BLUE)
        ws.merge_cells(start_row=r, start_column=1, end_row=r, end_column=ncol)
        r += 1
        for label, value in summary:
            ws.cell(row=r, column=1, value=label).font = Font(bold=True)
            ws.cell(row=r, column=2, value=value)
            r += 1

    ws.freeze_panes = f"A{hdr + 1}"
    return _save(wb)
