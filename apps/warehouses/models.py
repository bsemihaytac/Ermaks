"""Depo / stok alani modeli (sartname 5)."""
from django.db import models
from django.urls import reverse

from core.models import SoftDeleteModel, TimeStampedModel


class WarehouseType(models.TextChoices):
    MAIN = "main", "Ana Depo"
    HARDWARE = "hardware", "Hırdavat Deposu"
    RAW = "raw", "Hammadde Deposu"
    SEMI = "semi", "Yarı Mamul Deposu"
    FINISHED = "finished", "Mamul Deposu"
    CONSUMABLE = "consumable", "Sarf Deposu"


class Warehouse(TimeStampedModel, SoftDeleteModel):
    name = models.CharField("Depo adı", max_length=150)
    code = models.CharField("Depo kodu", max_length=30, unique=True)
    factory = models.ForeignKey(
        "factories.Factory",
        on_delete=models.PROTECT,
        related_name="warehouses",
        verbose_name="Bağlı fabrika",
    )
    warehouse_type = models.CharField(
        "Depo türü", max_length=20, choices=WarehouseType.choices, default=WarehouseType.MAIN
    )
    description = models.TextField("Açıklama", blank=True)
    is_active = models.BooleanField("Aktif", default=True)

    class Meta:
        verbose_name = "Depo"
        verbose_name_plural = "Depolar"
        ordering = ["factory__name", "name"]

    def __str__(self):
        return f"{self.name} ({self.code})"

    def get_absolute_url(self):
        return reverse("warehouses:detail", args=[self.pk])
