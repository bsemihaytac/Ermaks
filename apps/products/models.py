"""Urun / malzeme kartlari (sartname 5)."""
from django.db import models
from django.urls import reverse

from core.models import SoftDeleteModel, TimeStampedModel


class Unit(models.TextChoices):
    PIECE = "adet", "Adet"
    KG = "kg", "Kilogram"
    METER = "metre", "Metre"
    LITER = "litre", "Litre"
    PACK = "paket", "Paket"
    SET = "takim", "Takım"
    BOX = "kutu", "Kutu"


class ProductType(models.TextChoices):
    RAW = "raw", "Hammadde"
    SEMI = "semi", "Yarı Mamul"
    FINISHED = "finished", "Mamul"
    HARDWARE = "hardware", "Hırdavat"
    CONSUMABLE = "consumable", "Sarf Malzeme"
    SPARE = "spare", "Yedek Parça"


class ProductCategory(TimeStampedModel, SoftDeleteModel):
    name = models.CharField("Kategori adı", max_length=120, unique=True)
    description = models.CharField("Açıklama", max_length=255, blank=True)

    class Meta:
        verbose_name = "Ürün Kategorisi"
        verbose_name_plural = "Ürün Kategorileri"
        ordering = ["name"]

    def __str__(self):
        return self.name


class Product(TimeStampedModel, SoftDeleteModel):
    code = models.CharField("Ürün kodu", max_length=50, unique=True)
    name = models.CharField("Ürün adı", max_length=200)
    category = models.ForeignKey(
        ProductCategory,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="products",
        verbose_name="Kategori",
    )
    unit = models.CharField("Birim", max_length=10, choices=Unit.choices, default=Unit.PIECE)
    product_type = models.CharField(
        "Ürün türü", max_length=20, choices=ProductType.choices, default=ProductType.RAW
    )
    min_stock = models.DecimalField(
        "Minimum stok", max_digits=14, decimal_places=3, default=0
    )
    description = models.TextField("Açıklama", blank=True)
    is_active = models.BooleanField("Aktif", default=True)

    class Meta:
        verbose_name = "Ürün"
        verbose_name_plural = "Ürünler"
        ordering = ["name"]

    def __str__(self):
        return f"{self.code} - {self.name}"

    def get_absolute_url(self):
        return reverse("products:detail", args=[self.pk])

    @property
    def total_stock(self):
        """Tum depolardaki toplam stok."""
        from django.db.models import Sum

        agg = self.stock_items.aggregate(t=Sum("quantity"))
        return agg["t"] or 0
