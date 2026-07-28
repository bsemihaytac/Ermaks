"""Teklif yonetimi (sartname 7). Fiyatlar yalniz teklif icindir; muhasebe yok."""
from decimal import Decimal

from django.conf import settings
from django.db import models
from django.urls import reverse

from core.models import DocumentSequence, SoftDeleteModel, TimeStampedModel

TWO = Decimal("0.01")

# Turkce harfleri ASCII'ye cevir (teklif no bas harfleri icin: Çörtenlioğlu -> C)
_TR_ASCII = str.maketrans("çğıöşüÇĞİÖŞÜ", "cgiosuCGIOSU")


def initials_from_name(name):
    """Ad Soyad -> baş harfleri (ASCII, büyük). 'Korhan Çörtenlioğlu' -> 'KC'."""
    words = [w for w in (name or "").strip().split() if w]
    letters = "".join(w[0] for w in words)
    return (letters.translate(_TR_ASCII).upper()[:4]) or "XX"


class Currency(models.TextChoices):
    TL = "TL", "Türk Lirası (₺)"
    EUR = "EUR", "Euro (€)"
    USD = "USD", "Dolar ($)"


class QuoteStatus(models.TextChoices):
    DRAFT = "draft", "Taslak"
    SENT = "sent", "Gönderildi"
    APPROVED = "approved", "Onaylandı"
    REJECTED = "rejected", "Reddedildi"
    CANCELLED = "cancelled", "İptal edildi"


# Durum -> arayuz renk sinifi (sartname 19)
QUOTE_STATUS_CSS = {
    QuoteStatus.DRAFT: "status-gray",
    QuoteStatus.SENT: "status-yellow",
    QuoteStatus.APPROVED: "status-green",
    QuoteStatus.REJECTED: "status-red",
    QuoteStatus.CANCELLED: "status-gray",
}


class Quote(TimeStampedModel, SoftDeleteModel):
    number = models.CharField("Teklif numarası", max_length=30, unique=True, blank=True)
    customer = models.ForeignKey(
        "customers.Customer", on_delete=models.PROTECT,
        related_name="quotes", verbose_name="Müşteri",
    )
    salesperson = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
        related_name="quotes", verbose_name="Teklif Veren",
    )
    quote_date = models.DateField("Teklif tarihi")
    valid_until = models.DateField("Geçerlilik tarihi", null=True, blank=True)
    delivery_time = models.CharField("Teslim süresi", max_length=120, blank=True)
    currency = models.CharField(
        "Para birimi", max_length=3, choices=Currency.choices, default=Currency.TL
    )
    description = models.TextField("Açıklama", blank=True)
    notes = models.TextField("Notlar (PDF)", blank=True)
    prepared_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
        related_name="prepared_quotes", verbose_name="Hazırlayan",
    )
    status = models.CharField(
        "Durum", max_length=15, choices=QuoteStatus.choices, default=QuoteStatus.DRAFT
    )
    discount = models.DecimalField("İndirim (₺)", max_digits=16, decimal_places=2, default=0)
    tax_rate = models.DecimalField("KDV oranı (%)", max_digits=5, decimal_places=2, default=20)

    class Meta:
        verbose_name = "Teklif"
        verbose_name_plural = "Teklifler"
        ordering = ["-quote_date", "-id"]

    def __str__(self):
        return self.number or f"Teklif #{self.pk}"

    def get_absolute_url(self):
        return reverse("quotes:detail", args=[self.pk])

    def save(self, *args, **kwargs):
        if not self.number:
            self.number = self._generate_number()
        super().save(*args, **kwargs)

    def _generate_number(self):
        """ERM-YY-XX-DDMMseq  (ör. ERM-24-KC-18120002)
        ERM sabit · YY=yıl · XX=teklif verenin baş harfleri · DD=gün · MM=ay · seq=kaçıncı teklif.
        """
        from django.utils import timezone
        d = self.quote_date or timezone.localdate()
        initials = initials_from_name(self.salesperson.name) if self.salesperson_id else "XX"
        seq = DocumentSequence.next_value("ERM", d.year)
        return f"ERM-{d:%y}-{initials}-{d:%d}{d:%m}{seq:04d}"

    # --- Hesaplamalar ---
    @property
    def subtotal(self):
        return sum((line.line_total for line in self.lines.all()), Decimal("0"))

    @property
    def taxable_amount(self):
        return self.subtotal - (self.discount or Decimal("0"))

    @property
    def tax_amount(self):
        return (self.taxable_amount * (self.tax_rate or Decimal("0")) / Decimal("100")).quantize(TWO)

    @property
    def grand_total(self):
        return (self.taxable_amount + self.tax_amount).quantize(TWO)

    @property
    def status_css(self):
        return QUOTE_STATUS_CSS.get(self.status, "status-gray")

    @property
    def can_convert(self):
        return self.status == QuoteStatus.APPROVED and not self.orders.exists()


class QuoteLine(models.Model):
    quote = models.ForeignKey(Quote, on_delete=models.CASCADE, related_name="lines")
    product = models.ForeignKey(
        "products.Product", on_delete=models.SET_NULL, null=True, blank=True,
        verbose_name="Ürün",
    )
    description = models.CharField("Ürün açıklaması", max_length=300)
    quantity = models.DecimalField("Miktar", max_digits=16, decimal_places=3, default=1)
    unit = models.CharField("Birim", max_length=15, blank=True)
    unit_price = models.DecimalField("Birim fiyat (₺)", max_digits=16, decimal_places=2, default=0)

    class Meta:
        verbose_name = "Teklif Satırı"
        verbose_name_plural = "Teklif Satırları"
        ordering = ["id"]

    def __str__(self):
        return self.description

    @property
    def line_total(self):
        return (self.quantity * self.unit_price).quantize(TWO)
