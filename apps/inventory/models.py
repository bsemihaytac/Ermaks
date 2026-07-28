"""Stok kalemleri ve stok hareketleri (sartname 5).

StockItem: bir depodaki bir urunun anlik miktari (eldeki stok).
StockMovement: her stok hareketinin degismez kaydi.
"""
from decimal import Decimal

from django.conf import settings
from django.db import models


class MovementType(models.TextChoices):
    IN = "in", "Stok Girişi"
    OUT = "out", "Stok Çıkışı"
    TRANSFER = "transfer", "Transfer (Depo/Fabrika)"
    ADJUST = "adjust", "Sayım Düzeltmesi"
    PRODUCTION_OUT = "prod_out", "Üretime Malzeme Çıkışı"
    PRODUCTION_IN = "prod_in", "Üretimden Mamul Girişi"


class StockItem(models.Model):
    """Depo + urun bazinda eldeki stok miktari."""

    warehouse = models.ForeignKey(
        "warehouses.Warehouse",
        on_delete=models.PROTECT,
        related_name="stock_items",
        verbose_name="Depo",
    )
    product = models.ForeignKey(
        "products.Product",
        on_delete=models.PROTECT,
        related_name="stock_items",
        verbose_name="Ürün",
    )
    quantity = models.DecimalField(
        "Miktar", max_digits=16, decimal_places=3, default=Decimal("0")
    )
    updated_at = models.DateTimeField("Güncellenme", auto_now=True)

    class Meta:
        verbose_name = "Stok Kalemi"
        verbose_name_plural = "Stok Kalemleri"
        unique_together = ("warehouse", "product")
        ordering = ["warehouse", "product"]

    def __str__(self):
        return f"{self.product} @ {self.warehouse}: {self.quantity}"

    @property
    def is_below_min(self):
        return self.product.min_stock > 0 and self.quantity < self.product.min_stock


class StockMovement(models.Model):
    """Degismez stok hareket kaydi (sartname 5)."""

    number = models.CharField("İşlem numarası", max_length=30, unique=True)
    movement_type = models.CharField(
        "Hareket türü", max_length=15, choices=MovementType.choices
    )
    factory = models.ForeignKey(
        "factories.Factory",
        on_delete=models.PROTECT,
        related_name="stock_movements",
        verbose_name="Fabrika",
    )
    warehouse = models.ForeignKey(
        "warehouses.Warehouse",
        on_delete=models.PROTECT,
        related_name="movements",
        verbose_name="Depo",
    )
    target_warehouse = models.ForeignKey(
        "warehouses.Warehouse",
        on_delete=models.PROTECT,
        related_name="incoming_movements",
        null=True,
        blank=True,
        verbose_name="Hedef depo",
    )
    product = models.ForeignKey(
        "products.Product",
        on_delete=models.PROTECT,
        related_name="movements",
        verbose_name="Ürün",
    )
    quantity = models.DecimalField("Miktar", max_digits=16, decimal_places=3)
    unit = models.CharField("Birim", max_length=10, blank=True)
    description = models.TextField("Açıklama", blank=True)

    work_order = models.ForeignKey(
        "workorders.WorkOrder", on_delete=models.SET_NULL, null=True, blank=True,
        related_name="stock_movements", verbose_name="Bağlı iş emri",
    )

    document = models.FileField(
        "Belge / dosya", upload_to="stok_belgeleri/%Y/%m/", null=True, blank=True
    )

    created_at = models.DateTimeField("Tarih", auto_now_add=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name="stock_movements",
        verbose_name="İşlemi yapan",
    )

    class Meta:
        verbose_name = "Stok Hareketi"
        verbose_name_plural = "Stok Hareketleri"
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.number} - {self.get_movement_type_display()}"
