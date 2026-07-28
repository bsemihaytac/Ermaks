"""Siparis yonetimi (sartname 8)."""
from decimal import Decimal

from django.conf import settings
from django.db import models
from django.urls import reverse

from core.models import SoftDeleteModel, TimeStampedModel


class OrderStatus(models.TextChoices):
    WAITING = "waiting", "Bekliyor"
    PLANNED = "planned", "Planlandı"
    IN_PRODUCTION = "in_production", "Üretimde"
    PARTIAL = "partial", "Kısmi tamamlandı"
    COMPLETED = "completed", "Tamamlandı"
    SHIPPED = "shipped", "Sevk edildi"
    CANCELLED = "cancelled", "İptal edildi"


ORDER_STATUS_CSS = {
    OrderStatus.WAITING: "status-yellow",
    OrderStatus.PLANNED: "status-blue",
    OrderStatus.IN_PRODUCTION: "status-blue",
    OrderStatus.PARTIAL: "status-yellow",
    OrderStatus.COMPLETED: "status-green",
    OrderStatus.SHIPPED: "status-green",
    OrderStatus.CANCELLED: "status-gray",
}


class Order(TimeStampedModel, SoftDeleteModel):
    # Müşteri kendi sipariş numarasını verdiği için manuel girilir (boş olabilir).
    number = models.CharField(
        "Sipariş No (Müşteri)", max_length=50, unique=True, null=True, blank=True
    )
    customer = models.ForeignKey(
        "customers.Customer", on_delete=models.PROTECT,
        related_name="orders", verbose_name="Müşteri",
    )
    order_date = models.DateField("Sipariş tarihi")
    deadline = models.DateField("Termin tarihi", null=True, blank=True)
    delivery_address = models.TextField("Teslimat adresi", blank=True)
    description = models.TextField("Açıklama", blank=True)
    status = models.CharField(
        "Durum", max_length=20, choices=OrderStatus.choices, default=OrderStatus.WAITING
    )
    source_quote = models.ForeignKey(
        "quotes.Quote", on_delete=models.SET_NULL, null=True, blank=True,
        related_name="orders", verbose_name="Kaynak teklif",
    )

    class Meta:
        verbose_name = "Sipariş"
        verbose_name_plural = "Siparişler"
        ordering = ["-order_date", "-id"]

    def __str__(self):
        return self.number or f"Sipariş #{self.pk}"

    def get_absolute_url(self):
        return reverse("orders:detail", args=[self.pk])

    def save(self, *args, **kwargs):
        # Sipariş No: müşteri verdiyse o girilir; boş bırakılırsa teklif no kullanılır.
        if not self.number and self.source_quote_id:
            candidate = self.source_quote.number
            if candidate and not Order.all_objects.exclude(pk=self.pk).filter(
                number=candidate
            ).exists():
                self.number = candidate
        # Boş numara "" yerine NULL olsun (unique kısıtı: birden çok boş kayıt)
        if not self.number:
            self.number = None
        super().save(*args, **kwargs)

    @property
    def total_quantity(self):
        return sum((l.quantity for l in self.lines.all()), Decimal("0"))

    @property
    def completed_quantity(self):
        return sum((l.completed_quantity for l in self.lines.all()), Decimal("0"))

    @property
    def completion_percent(self):
        total = self.total_quantity
        if total <= 0:
            return 0
        return int((self.completed_quantity / total) * 100)

    @property
    def is_overdue(self):
        from django.utils import timezone
        if not self.deadline:
            return False
        return (
            self.deadline < timezone.localdate()
            and self.status not in (OrderStatus.COMPLETED, OrderStatus.SHIPPED, OrderStatus.CANCELLED)
        )

    @property
    def status_css(self):
        return ORDER_STATUS_CSS.get(self.status, "status-gray")


class OrderLine(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="lines")
    product = models.ForeignKey(
        "products.Product", on_delete=models.SET_NULL, null=True, blank=True,
        verbose_name="Ürün",
    )
    description = models.CharField("Açıklama", max_length=300, blank=True)
    quantity = models.DecimalField("Miktar", max_digits=16, decimal_places=3, default=1)
    unit = models.CharField("Birim", max_length=15, blank=True)
    completed_quantity = models.DecimalField("Tamamlanan", max_digits=16, decimal_places=3, default=0)
    deadline = models.DateField("Termin", null=True, blank=True)

    class Meta:
        verbose_name = "Sipariş Satırı"
        verbose_name_plural = "Sipariş Satırları"
        ordering = ["id"]

    def __str__(self):
        return self.description or (self.product.name if self.product else "-")

    @property
    def remaining_quantity(self):
        return max(self.quantity - self.completed_quantity, Decimal("0"))
