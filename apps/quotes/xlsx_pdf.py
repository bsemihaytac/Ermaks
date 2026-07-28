"""Teklif PDF'ini ERMAKS Excel sablonundan BIREBIR uretir.

Windows + Microsoft Excel varsa: sablonun kopyasi acilir, "TL TEKLIF"
sayfasindaki hucrelere teklif verisi yazilir ve Excel'in kendi yazdirma
motoruyla PDF'e aktarilir. Boylece logo, bina filigrani, kenarliklar ve
fontlar sablonla birebir ayni olur.

Excel yoksa ( or. Docker/Linux) ImportError/RuntimeError firlatir; cagiran
taraf reportlab tabanli `pdf.generate_quote_pdf`'e duser.
"""
import os
import re
import shutil
import tempfile
import zipfile
from decimal import Decimal

from django.conf import settings

TEMPLATE_PATH = os.path.join(
    settings.BASE_DIR, "apps", "quotes", "xlsx_template", "teklif_template.xlsx"
)
# Para birimine göre şablon sayfası
CURRENCY_SHEETS = {
    "TL": "TL TEKLİF",
    "EUR": "EURO TEKLİF",
    "USD": "DOLAR TEKLİF",
}
XL_TYPE_PDF = 0

# TL TEKLIF sayfasindaki kalem satirlari (en fazla 8 kalem)
LINE_ROWS = list(range(22, 30))  # 22..29


def excel_available():
    try:
        import win32com.client  # noqa: F401
        return os.name == "nt" and os.path.exists(TEMPLATE_PATH)
    except Exception:
        return False


def _num(value):
    return float(Decimal(str(value or 0)))


_PROT_RE = re.compile(rb"<(sheetProtection|workbookProtection)\b[^>]*/>")


def _copy_without_protection(src, dst):
    """xlsx (zip) icindeki sayfa/kitap koruma etiketlerini kaldirarak kopyalar.

    openpyxl ile yeniden kaydetmek WMF logoyu dusurdugunden, zip icerigi
    dogrudan islenir; boylece logo, cizimler ve filigran korunur.
    """
    with zipfile.ZipFile(src, "r") as zin, zipfile.ZipFile(dst, "w", zipfile.ZIP_DEFLATED) as zout:
        for item in zin.infolist():
            data = zin.read(item.filename)
            if item.filename.startswith("xl/worksheets/") and item.filename.endswith(".xml"):
                data = _PROT_RE.sub(b"", data)
            elif item.filename == "xl/workbook.xml":
                data = _PROT_RE.sub(b"", data)
            zout.writestr(item, data)


def generate_quote_pdf_excel(quote):
    """Teklifi sablondan doldurup PDF bytes dondurur. Excel gerektirir."""
    import pythoncom
    import win32com.client

    if not os.path.exists(TEMPLATE_PATH):
        raise RuntimeError(f"Sablon bulunamadi: {TEMPLATE_PATH}")

    tmpdir = tempfile.mkdtemp(prefix="teklif_")
    xlsx_path = os.path.join(tmpdir, "teklif.xlsx")
    pdf_path = os.path.join(tmpdir, "teklif.pdf")
    _copy_without_protection(TEMPLATE_PATH, xlsx_path)

    pythoncom.CoInitialize()
    excel = None
    wb = None
    try:
        excel = win32com.client.DispatchEx("Excel.Application")
        excel.Visible = False
        excel.DisplayAlerts = False
        excel.ScreenUpdating = False
        # Makine yerelinden bagimsiz Turkce sayi bicimi (1.234.567,89)
        try:
            excel.UseSystemSeparators = False
            excel.DecimalSeparator = ","
            excel.ThousandsSeparator = "."
        except Exception:
            pass

        wb = excel.Workbooks.Open(xlsx_path, ReadOnly=False)
        sheet_name = CURRENCY_SHEETS.get(quote.currency, "TL TEKLİF")
        ws = wb.Worksheets(sheet_name)

        # Sayfa korumasini kaldir (sablon korumali)
        try:
            ws.Unprotect()
        except Exception:
            pass

        c = quote.customer
        # --- Firma ust bilgisi: sablon metni hucreye sigmayip kesiliyor;
        #     temiz degerlerle yaz ve fonta sigdir ---
        ws.Range("D3").Value = "ERMAKS MÜH. MAK. MAD. SANAYİ TİCARET LTD. ŞTİ."
        ws.Range("D3").Font.Size = 8.5
        ws.Range("D4").Value = "SARAY MAH. SARAYKENT CAD. NO:21 KAZAN / ANKARA"
        ws.Range("D4").Font.Size = 8
        ws.Range("D5").Value = "OSTİM VD. NO:364 028 9178"
        ws.Range("D5").Font.Size = 8

        # --- Teklif Veren: seçilen çalışan (otomatik) ---
        sp = quote.salesperson
        if sp is not None:
            ws.Range("C14").Value = sp.name
            if sp.phone:
                ws.Range("C17").Value = sp.phone
            if sp.email:
                ws.Range("C18").Value = sp.email

        # --- Ust bilgi ---
        ws.Range("H7").Value = quote.quote_date.strftime("%d/%m/%Y")
        ws.Range("H8").Value = quote.number

        # --- Teklif Edilen (musteri) ---
        ws.Range("G14").Value = c.contact_person or ""
        ws.Range("G15").Value = c.name or ""
        ws.Range("G16").Value = c.address or ""
        ws.Range("G17").Value = c.phone or ""
        ws.Range("G18").Value = ""  # TALEP NO

        # --- Kalemler --- (satır no'ları 1'den başlar: 1,2,3…)
        lines = list(quote.lines.all())[: len(LINE_ROWS)]
        for i, row in enumerate(LINE_ROWS, start=1):
            ws.Range(f"A{row}").Value = i  # sıra no
            if i <= len(lines):
                line = lines[i - 1]
                desc = line.description or (line.product.name if line.product else "")
                ws.Range(f"B{row}").Value = desc
                ws.Range(f"E{row}").Value = line.unit or ""
                ws.Range(f"F{row}").Value = _num(line.quantity)
                ws.Range(f"G{row}").Value = _num(line.unit_price)
                # H{row} = F*G formulu sablonda mevcut, dokunmuyoruz
            else:
                for col in ("B", "E", "F", "G", "H"):
                    ws.Range(f"{col}{row}").Value = None

        # --- Indirim / KDV ---
        ws.Range("H32").Value = _num(quote.discount)  # İNDİRİM
        rate = _num(quote.tax_rate)
        ws.Range("G34").Value = f"KDV %{rate:g}"
        ws.Range("H34").Formula = f"=H33*{rate / 100}"

        # --- Notlar (kullanıcının girdiği; her satır B31/B32/B33) ---
        note_lines = [ln for ln in (quote.notes or "").splitlines() if ln.strip()]
        if not note_lines:
            default_note = (
                f"{quote.delivery_time} vadeli hazırlanmıştır." if quote.delivery_time
                else "Fiyatlarımıza nakliye dahildir."
            )
            note_lines = [default_note, "FİYATLARIMIZA NAKLİYE DAHİLDİR."]
        note_cells = ["B31", "B32", "B33"]
        for cell, text in zip(note_cells, note_lines[:3]):
            ws.Range(cell).Value = text
        for cell in note_cells[len(note_lines[:3]):]:
            ws.Range(cell).Value = ""

        # --- Yazdirma ayari: tek sayfa, sadece bu sayfayi PDF yap ---
        ps = ws.PageSetup
        ps.Zoom = False
        ps.FitToPagesWide = 1
        ps.FitToPagesTall = 1
        ws.ExportAsFixedFormat(XL_TYPE_PDF, pdf_path)

        wb.Close(SaveChanges=False)
        wb = None
        excel.Quit()
        excel = None

        with open(pdf_path, "rb") as fh:
            data = fh.read()
        return data
    finally:
        try:
            if wb is not None:
                wb.Close(SaveChanges=False)
        except Exception:
            pass
        try:
            if excel is not None:
                excel.Quit()
        except Exception:
            pass
        pythoncom.CoUninitialize()
        shutil.rmtree(tmpdir, ignore_errors=True)
