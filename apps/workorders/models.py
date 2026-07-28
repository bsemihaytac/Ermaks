"""İş emri yönetimi (sartname 9).

İş emri tamamlandığında: üretilen mamul seçilen depoya STOK GİRİŞİ olur,
kullanılan malzemeler kaynak depodan STOK ÇIKIŞI olarak düşülür.
"""
from decimal import Decimal

from django.conf import settings
from django.db import models
from django.urls import reverse

from core.models import DocumentSequence, SoftDeleteModel, TimeStampedModel


class WorkOrderStatus(models.TextChoices):
    DRAFT = "draft", "Taslak"
    WAITING = "waiting", "Bekliyor"
    IN_PRODUCTION = "in_production", "Üretimde"
    STOPPED = "stopped", "Durduruldu"
    COMPLETED = "completed", "Tamamlandı"
    CANCELLED = "cancelled", "İptal edildi"


WORKORDER_STATUS_CSS = {
    WorkOrderStatus.DRAFT: "status-gray",
    WorkOrderStatus.WAITING: "status-yellow",
    WorkOrderStatus.IN_PRODUCTION: "status-blue",
    WorkOrderStatus.STOPPED: "status-red",
    WorkOrderStatus.COMPLETED: "status-green",
    WorkOrderStatus.CANCELLED: "status-gray",
}


class WorkOrder(TimeStampedModel, SoftDeleteModel):
    number = models.CharField("İş emri numarası", max_length=30, unique=True, blank=True)
    source_order = models.ForeignKey(
        "orders.Order", on_delete=models.SET_NULL, null=True, blank=True,
        related_name="work_orders", verbose_name="Bağlı sipariş",
    )
    product = models.ForeignKey(
        "products.Product", on_delete=models.PROTECT,
        related_name="work_orders", verbose_name="Üretilecek ürün",
    )
    planned_quantity = models.DecimalField("Planlanan miktar", max_digits=16, decimal_places=3, default=1)
    produced_quantity = models.DecimalField("Üretilen miktar", max_digits=16, decimal_places=3, default=0)
    factory = models.ForeignKey(
        "factories.Factory", on_delete=models.PROTECT,
        related_name="work_orders", verbose_name="Fabrika",
    )
    machine = models.ForeignKey(
        "machines.Machine", on_delete=models.SET_NULL, null=True, blank=True,
        related_name="work_orders", verbose_name="Makine",
    )
    responsible = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
        related_name="work_orders", verbose_name="Sorumlu personel",
    )
    target_warehouse = models.ForeignKey(
        "warehouses.Warehouse", on_delete=models.PROTECT, null=True, blank=True,
        related_name="workorder_targets", verbose_name="Mamul deposu (stok girişi)",
    )
    start_date = models.DateField("Başlangıç tarihi", null=True, blank=True)
    deadline = models.DateField("Termin tarihi", null=True, blank=True)
    completion_date = models.DateField("Tamamlanma tarihi", null=True, blank=True)
    description = models.TextField("Açıklama", blank=True)
    status = models.CharField(
        "Durum", max_length=15, choices=WorkOrderStatus.choices, default=WorkOrderStatus.DRAFT
    )
    stock_posted = models.BooleanField("Stok işlendi", default=False)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
        related_name="+", verbose_name="Oluşturan",
    )

    class Meta:
        verbose_name = "İş Emri"
        verbose_name_plural = "İş Emirleri"
        ordering = ["-created_at", "-id"]

    def __str__(self):
        return self.number or f"İş Emri #{self.pk}"

    def get_absolute_url(self):
        return reverse("workorders:detail", args=[self.pk])

    def save(self, *args, **kwargs):
        if not self.number:
            self.number = DocumentSequence.next_number("ISE")
        super().save(*args, **kwargs)

    @property
    def status_css(self):
        return WORKORDER_STATUS_CSS.get(self.status, "status-gray")

    @property
    def completion_percent(self):
        if self.planned_quantity <= 0:
            return 0
        return min(int((self.produced_quantity / self.planned_quantity) * 100), 100)

    @property
    def is_completed(self):
        return self.status == WorkOrderStatus.COMPLETED


class WorkOrderMaterial(models.Model):
    """İş emrinde kullanılacak malzeme (tamamlanınca stoktan düşülür)."""

    work_order = models.ForeignKey(WorkOrder, on_delete=models.CASCADE, related_name="materials")
    product = models.ForeignKey(
        "products.Product", on_delete=models.PROTECT, verbose_name="Malzeme",
    )
    quantity = models.DecimalField("Miktar", max_digits=16, decimal_places=3, default=1)
    unit = models.CharField("Birim", max_length=15, blank=True)
    source_warehouse = models.ForeignKey(
        "warehouses.Warehouse", on_delete=models.PROTECT, null=True, blank=True,
        related_name="workorder_materials", verbose_name="Kaynak depo",
    )

    class Meta:
        verbose_name = "İş Emri Malzemesi"
        verbose_name_plural = "İş Emri Malzemeleri"
        ordering = ["id"]

    def __str__(self):
        return f"{self.product} x {self.quantity}"
