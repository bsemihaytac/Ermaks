"""Teklif PDF ciktisi (sartname 7).

ERMAKS'in "TL TEKLIF" Excel sablonu birebir taklit edilir:
- Ust bilgi: logo + firma bilgileri + "FIYAT TEKLIFI" + tarih/no
- Teklif Veren / Teklif Edilen kutulari
- Turuncu baslikli kalem tablosu (YAPILACAK IS / BIRIM / MIKTAR / BIRIM FIYAT / TOPLAM)
- Sag altta 7 satirlik toplam blogu (Ara Toplam, Indirim, KDV, Toplam Fiyat)
- Imza/kase kutulari ve filigran

Turkce karakterler icin Windows'ta Arial, Docker'da DejaVuSans fontu kaydedilir.
"""
import io
import os

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle,
)

# --- Renkler (Excel sablonundan) ---
ORANGE = colors.HexColor("#FF5722")        # basliklar
NAVY = colors.HexColor("#1F3864")          # teklif no / mavi baslik
SLATE = colors.HexColor("#333F4F")         # etiketler
HEADER_BG = colors.HexColor("#F3F3F3")     # ust bilgi zemini
TOTAL_BG = colors.HexColor("#D9EAD3")      # toplam fiyat vurgusu
BORDER = colors.HexColor("#BFC5CE")

# --- Teklif veren (ERMAKS) sabit bilgileri ---
ERMAKS = {
    "company": "ERMAKS MÜHENDİSLİK",
    "legal": "ERMAKS MÜH. MAK. MAD. SANAYİ TİCARET LTD. ŞTİ.",
    "address": "SARAY MAH. SARAYKENT CAD. NO:21 KAZAN / ANKARA",
    "tax": "OSTİM VD. NO:364 028 9178",
    "phone": "0312 354 77 58",
    "web": "www.ermaksmuhendislik.com.tr",
    "person": "KORHAN ÇÖRTENLİOĞLU",
    "mail": "korhan@ermaksmuhendislik.com.tr",
}

_FONT = "Helvetica"
_FONT_BOLD = "Helvetica-Bold"
_FONT_CANDIDATES = [
    ("AppFont", ["C:/Windows/Fonts/arial.ttf",
                 "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
                 "/usr/share/fonts/dejavu/DejaVuSans.ttf"]),
    ("AppFont-Bold", ["C:/Windows/Fonts/arialbd.ttf",
                      "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
                      "/usr/share/fonts/dejavu/DejaVuSans-Bold.ttf"]),
]


def _register_fonts():
    global _FONT, _FONT_BOLD
    reg = {}
    for name, paths in _FONT_CANDIDATES:
        for path in paths:
            if os.path.exists(path):
                try:
                    pdfmetrics.registerFont(TTFont(name, path))
                    reg[name] = True
                    break
                except Exception:
                    continue
    if "AppFont" in reg:
        _FONT = "AppFont"
        _FONT_BOLD = "AppFont-Bold" if "AppFont-Bold" in reg else "AppFont"


_register_fonts()


def _money(value, symbol=False):
    s = f"{value:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return f"₺{s}" if symbol else s


def _p(text, size=9, bold=False, color=colors.black, align=0, leading=None):
    return Paragraph(
        text,
        ParagraphStyle(
            "x", fontName=_FONT_BOLD if bold else _FONT, fontSize=size,
            textColor=color, alignment=align, leading=leading or size + 2,
        ),
    )


def _watermark(canvas, doc):
    """Sayfaya soluk ERMAKS filigrani ve alt web adresi ekler."""
    canvas.saveState()
    canvas.setFont(_FONT_BOLD, 60)
    canvas.setFillColor(colors.HexColor("#F2C6B8"))
    canvas.translate(A4[0] / 2, A4[1] / 2)
    canvas.rotate(30)
    canvas.drawCentredString(0, 0, "ERMAKS")
    canvas.restoreState()
    # Alt web adresi (www.ermaksmuhendislik.com.tr - vurgulu orta kisim)
    canvas.saveState()
    canvas.setFont(_FONT_BOLD, 10)
    parts = [("www.", SLATE), ("ermaksmuhendislik", ORANGE), (".com.tr", SLATE)]
    total_w = sum(pdfmetrics.stringWidth(t, _FONT_BOLD, 10) for t, _ in parts)
    x = A4[0] / 2 - total_w / 2
    for text, col in parts:
        canvas.setFillColor(col)
        canvas.drawString(x, 12 * mm, text)
        x += pdfmetrics.stringWidth(text, _FONT_BOLD, 10)
    canvas.restoreState()


def _header_block(quote):
    """Logo + firma bilgileri + FIYAT TEKLIFI + tarih/no."""
    logo = [
        _p("ERMAKS", size=21, bold=True, color=colors.HexColor("#222222")),
        _p("MÜHENDİSLİK", size=10.5, bold=True, color=ORANGE),
    ]
    company = [
        _p(ERMAKS["legal"], size=9, bold=True, color=SLATE),
        _p(ERMAKS["address"], size=7.5, color=SLATE),
        _p(ERMAKS["tax"], size=7.5, color=SLATE),
        _p(ERMAKS["phone"], size=8, color=SLATE),
        _p(ERMAKS["web"], size=8, color=SLATE),
    ]
    right = Table(
        [
            [_p("FİYAT TEKLİFİ", size=15, bold=True, color=colors.red, align=2)],
            [_p(quote.quote_date.strftime("%d/%m/%Y"), size=12, bold=True, color=NAVY, align=2)],
            [_p(quote.number, size=12, bold=True, color=NAVY, align=2)],
        ],
        colWidths=[55 * mm],
    )
    right.setStyle(TableStyle([
        ("TOPPADDING", (0, 0), (-1, -1), 1), ("BOTTOMPADDING", (0, 0), (-1, -1), 1),
        ("RIGHTPADDING", (0, 0), (-1, -1), 0),
    ]))

    logo_tbl = Table([[l] for l in logo], colWidths=[46 * mm])
    logo_tbl.setStyle(TableStyle([("TOPPADDING", (0, 0), (-1, -1), 0),
                                  ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
                                  ("LEFTPADDING", (0, 0), (-1, -1), 2)]))
    comp_tbl = Table([[c] for c in company], colWidths=[78 * mm])
    comp_tbl.setStyle(TableStyle([("TOPPADDING", (0, 0), (-1, -1), 0),
                                  ("BOTTOMPADDING", (0, 0), (-1, -1), 1)]))

    header = Table([[logo_tbl, comp_tbl, right]], colWidths=[47 * mm, 78 * mm, 55 * mm])
    header.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), HEADER_BG),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 8),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
        ("LEFTPADDING", (0, 0), (0, 0), 8),
        ("LINEBELOW", (0, 0), (-1, -1), 2.5, ORANGE),
        ("LINEABOVE", (0, 0), (-1, -1), 2.5, ORANGE),
    ]))
    return header


def _party_box(title, rows):
    """Teklif Veren / Teklif Edilen kutusu."""
    data = [[_p(title, size=9, bold=True, color=NAVY), ""]]
    for label, value in rows:
        data.append([_p(label, size=8.5, color=SLATE), _p(value or "", size=8.5)])
    tbl = Table(data, colWidths=[26 * mm, 62 * mm])
    tbl.setStyle(TableStyle([
        ("SPAN", (0, 0), (1, 0)),
        ("LINEBELOW", (0, 0), (1, 0), 0.75, ORANGE),
        ("BOX", (0, 0), (-1, -1), 0.5, BORDER),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("TOPPADDING", (0, 0), (-1, -1), 3),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
    ]))
    return tbl


def _parties(quote):
    c = quote.customer
    sp = quote.salesperson
    person = sp.name if sp else ERMAKS["person"]
    phone = (sp.phone or ERMAKS["phone"]) if sp else ERMAKS["phone"]
    mail = (sp.email or ERMAKS["mail"]) if sp else ERMAKS["mail"]
    left = _party_box("Teklif Veren", [
        ("İsim Soyisim", person),
        ("Firma Adı", ERMAKS["company"]),
        ("Adres", ERMAKS["address"]),
        ("Telefon", phone),
        ("Mail", mail),
    ])
    right = _party_box("Teklif Edilen", [
        ("İsim Soyisim", c.contact_person),
        ("Firma Adı", c.name),
        ("Adres", c.address),
        ("Telefon", c.phone),
        ("TALEP NO", ""),
    ])
    wrap = Table([[left, right]], colWidths=[90 * mm, 90 * mm])
    wrap.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"),
                              ("LEFTPADDING", (0, 0), (0, 0), 0),
                              ("RIGHTPADDING", (1, 0), (1, 0), 0),
                              ("LEFTPADDING", (1, 0), (1, 0), 4)]))
    return wrap


def _items_table(quote):
    head = [
        _p("YAPILACAK İŞ", size=9, bold=True, color=colors.white, align=0),
        _p("BİRİM", size=9, bold=True, color=colors.white, align=1),
        _p("MİKTAR", size=9, bold=True, color=colors.white, align=1),
        _p("BİRİM FİYAT (TL)", size=8.5, bold=True, color=colors.white, align=1),
        _p("TOPLAM FİYAT (TL)", size=8.5, bold=True, color=colors.white, align=1),
    ]
    data = [["#"] + head]
    data[0][0] = _p("#", size=9, bold=True, color=colors.white, align=1)

    lines = list(quote.lines.all())
    for i, line in enumerate(lines, start=1):
        desc = line.description or (line.product.name if line.product else "")
        qty = f"{line.quantity:.3f}".rstrip("0").rstrip(".")
        data.append([
            _p(str(i), size=9, align=1),
            _p(desc, size=9),
            _p(line.unit or "", size=9, align=1),
            _p(qty, size=9, align=1),
            _p(_money(line.unit_price), size=9, align=2),
            _p(_money(line.line_total), size=9, align=2),
        ])
    # Sablon gorunumu icin en az birkac bos satir
    for j in range(max(0, 4 - len(lines))):
        data.append([_p(str(len(lines) + j + 1), size=9, align=1), "", "", "", "", ""])

    tbl = Table(
        data,
        colWidths=[10 * mm, 78 * mm, 20 * mm, 22 * mm, 25 * mm, 25 * mm],
        repeatRows=1,
    )
    tbl.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), ORANGE),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("GRID", (0, 0), (-1, -1), 0.5, BORDER),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#FAFAFA")]),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ("LEFTPADDING", (0, 0), (-1, -1), 5),
        ("RIGHTPADDING", (0, 0), (-1, -1), 5),
    ]))
    return tbl


def _note_and_totals(quote):
    # Sol: NOT (kullanicinin girdigi notlar)
    raw = [ln for ln in (quote.notes or "").splitlines() if ln.strip()]
    if not raw:
        raw = []
        if quote.delivery_time:
            raw.append(f"{quote.delivery_time} vadeli hazırlanmıştır.")
        raw.append("Fiyatlarımıza nakliye dahildir.")
    note_lines = [_p(("NOT: " if i == 0 else "") + t, size=9, bold=True) for i, t in enumerate(raw)]
    note_tbl = Table([[n] for n in note_lines], colWidths=[100 * mm])
    note_tbl.setStyle(TableStyle([("TOPPADDING", (0, 0), (-1, -1), 2),
                                  ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
                                  ("LEFTPADDING", (0, 0), (-1, -1), 0)]))

    # Sag: toplamlar (Excel'deki 7 satir)
    rows = [
        ("ARA TOPLAM", _money(quote.subtotal, True)),
        ("İNDİRİM", _money(quote.discount, True)),
        ("ARA TOPLAM", _money(quote.taxable_amount, True)),
        (f"KDV %{('%f' % quote.tax_rate).rstrip('0').rstrip('.')}", _money(quote.tax_amount, True)),
        ("ARA TOPLAM", _money(quote.taxable_amount + quote.tax_amount, True)),
        ("DİĞER", _money(0, True)),
    ]
    tdata = [[_p(l, size=8.5, bold=True, color=SLATE, align=2), _p(v, size=9, align=2)] for l, v in rows]
    tdata.append([
        _p("TOPLAM FİYAT", size=11, bold=True, color=SLATE, align=2),
        _p(_money(quote.grand_total, True), size=13, bold=True, align=2),
    ])
    totals = Table(tdata, colWidths=[42 * mm, 38 * mm])
    totals.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LINEBELOW", (0, 0), (-1, -2), 0.4, BORDER),
        ("BACKGROUND", (0, -1), (-1, -1), TOTAL_BG),
        ("BOX", (0, -1), (-1, -1), 1, colors.HexColor("#7FB069")),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ("RIGHTPADDING", (0, 0), (-1, -1), 6),
    ]))

    wrap = Table([[note_tbl, totals]], colWidths=[100 * mm, 80 * mm])
    wrap.setStyle(TableStyle([("VALIGN", (0, 0), (0, 0), "TOP"),
                              ("VALIGN", (1, 0), (1, 0), "TOP"),
                              ("LEFTPADDING", (0, 0), (0, 0), 0),
                              ("RIGHTPADDING", (1, 0), (1, 0), 0)]))
    return wrap


def _signatures():
    def box(title):
        data = [
            [_p(title, size=10, color=SLATE, align=1)],
            [_p("ADI SOYADI", size=9, color=SLATE, align=1)],
            [Spacer(1, 14 * mm)],
            [_p("İMZA / KAŞE", size=9, color=SLATE, align=1)],
        ]
        t = Table(data, colWidths=[88 * mm])
        t.setStyle(TableStyle([
            ("BOX", (0, 0), (-1, -1), 0.5, BORDER),
            ("LINEBELOW", (0, 0), (-1, 0), 0.5, BORDER),
            ("LINEBELOW", (0, 1), (-1, 1), 0.5, BORDER),
            ("TOPPADDING", (0, 0), (-1, -1), 5),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ]))
        return t

    wrap = Table([[box("ERMAKS MÜHENDİSLİK"), box("İLGİLİ FİRMANIN")]],
                 colWidths=[90 * mm, 90 * mm])
    wrap.setStyle(TableStyle([("LEFTPADDING", (0, 0), (0, 0), 0),
                              ("RIGHTPADDING", (1, 0), (1, 0), 0),
                              ("LEFTPADDING", (1, 0), (1, 0), 4),
                              ("VALIGN", (0, 0), (-1, -1), "TOP")]))
    return wrap


def generate_quote_pdf(quote):
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer, pagesize=A4,
        leftMargin=15 * mm, rightMargin=15 * mm,
        topMargin=12 * mm, bottomMargin=18 * mm,
        title=f"Teklif {quote.number}",
    )
    elements = [
        _header_block(quote),
        Spacer(1, 6 * mm),
        _parties(quote),
        Spacer(1, 5 * mm),
        _items_table(quote),
        Spacer(1, 5 * mm),
        _note_and_totals(quote),
        Spacer(1, 12 * mm),
        _signatures(),
    ]
    doc.build(elements, onFirstPage=_watermark, onLaterPages=_watermark)
    buffer.seek(0)
    return buffer.read()
