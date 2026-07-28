"""Sevkiyat takibi (sartname 11).

Sevkiyat yapıldığında (Sevk edildi) mamul otomatik stoktan düşülür.
"""
from decimal import Decimal

from django.conf import settings
from django.db import models
from django.urls import reverse
from django.utils import timezone

from core.models import DocumentSequence, SoftDeleteModel, TimeStampedModel


class ShipmentStatus(models.TextChoices):
    PREPARING = "preparing", "Hazırlanıyor"
    SHIPPED = "shipped", "Sevk edildi"
    CANCELLED = "cancelled", "İptal edildi"


SHIPMENT_STATUS_CSS = {
    ShipmentStatus.PREPARING: "status-yellow",
    ShipmentStatus.SHIPPED: "status-green",
    ShipmentStatus.CANCELLED: "status-gray",
}


class Shipment(TimeStampedModel, SoftDeleteModel):
    number = models.CharField("Sevkiyat numarası", max_length=30, unique=True, blank=True)
    order = models.ForeignKey(
        "orders.Order", on_delete=models.PROTECT,
        related_name="shipments", verbose_name="Sipariş",
    )
    customer = models.ForeignKey(
        "customers.Customer", on_delete=models.PROTECT,
        related_name="shipments", verbose_name="Müşteri",
    )
    warehouse = models.ForeignKey(
        "warehouses.Warehouse", on_delete=models.PROTECT, null=True, blank=True,
        related_name="shipments", verbose_name="Sevk deposu (stok çıkışı)",
    )
    ship_date = models.DateField("Sevk tarihi", default=timezone.localdate)
    vehicle_plate = models.CharField("Araç plakası", max_length=30, blank=True)
    driver = models.CharField("Şoför", max_length=120, blank=True)
    waybill_number = models.CharField("İrsaliye numarası", max_length=50, blank=True)
    description = models.TextField("Açıklama", blank=True)
    status = models.CharField(
        "Durum", max_length=15, choices=ShipmentStatus.choices, default=ShipmentStatus.PREPARING
    )
    stock_posted = models.BooleanField("Stok işlendi", default=False)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
        related_name="+", verbose_name="Oluşturan",
    )

    class Meta:
        verbose_name = "Sevkiyat"
        verbose_name_plural = "Sevkiyatlar"
        ordering = ["-ship_date", "-id"]

    def __str__(self):
        return self.number or f"Sevkiyat #{self.pk}"

    def get_absolute_url(self):
        return reverse("shipments:detail", args=[self.pk])

    def save(self, *args, **kwargs):
        if not self.number:
            self.number = DocumentSequence.next_number("SVK")
        if self.customer_id is None and self.order_id:
            self.customer = self.order.customer
        super().save(*args, **kwargs)

    @property
    def status_css(self):
        return SHIPMENT_STATUS_CSS.get(self.status, "status-gray")

    @property
    def is_shipped(self):
        return self.status == ShipmentStatus.SHIPPED


class ShipmentLine(models.Model):
    shipment = models.ForeignKey(Shipment, on_delete=models.CASCADE, related_name="lines")
    product = models.ForeignKey(
        "products.Product", on_delete=models.PROTECT, verbose_name="Ürün",
    )
    order_quantity = models.DecimalField("Sipariş miktarı", max_digits=16, decimal_places=3, default=0)
    shipped_quantity = models.DecimalField("Sevk edilen miktar", max_digits=16, decimal_places=3, default=0)
    posted_quantity = models.DecimalField("Stoktan düşülen", max_digits=16, decimal_places=3, default=0)
    unit = models.CharField("Birim", max_length=15, blank=True)

    class Meta:
        verbose_name = "Sevkiyat Satırı"
        verbose_name_plural = "Sevkiyat Satırları"
        ordering = ["id"]

    def __str__(self):
        return f"{self.product} x {self.shipped_quantity}"

    @property
    def remaining(self):
        return max(self.order_quantity - self.shipped_quantity, Decimal("0"))
