"""Malzeme talep formu (sartname 10).

Uretim/fabrika personeli depodan malzeme talep eder; depo personeli
talebi karsiladiginda otomatik STOK CIKISI olusur.
"""
from decimal import Decimal

from django.conf import settings
from django.db import models
from django.urls import reverse
from django.utils import timezone

from core.models import DocumentSequence, SoftDeleteModel, TimeStampedModel


class MaterialRequestStatus(models.TextChoices):
    WAITING = "waiting", "Bekliyor"
    APPROVED = "approved", "Onaylandı"
    PARTIAL = "partial", "Kısmi karşılandı"
    FULFILLED = "fulfilled", "Karşılandı"
    REJECTED = "rejected", "Reddedildi"
    CANCELLED = "cancelled", "İptal edildi"


MR_STATUS_CSS = {
    MaterialRequestStatus.WAITING: "status-yellow",
    MaterialRequestStatus.APPROVED: "status-blue",
    MaterialRequestStatus.PARTIAL: "status-yellow",
    MaterialRequestStatus.FULFILLED: "status-green",
    MaterialRequestStatus.REJECTED: "status-red",
    MaterialRequestStatus.CANCELLED: "status-gray",
}

CLOSED_STATUSES = {
    MaterialRequestStatus.FULFILLED,
    MaterialRequestStatus.REJECTED,
    MaterialRequestStatus.CANCELLED,
}


class MaterialRequest(TimeStampedModel, SoftDeleteModel):
    number = models.CharField("Talep numarası", max_length=30, unique=True, blank=True)
    request_date = models.DateField("Talep tarihi", default=timezone.localdate)
    requester = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
        related_name="material_requests", verbose_name="Talep eden",
    )
    factory = models.ForeignKey(
        "factories.Factory", on_delete=models.PROTECT,
        related_name="material_requests", verbose_name="Fabrika",
    )
    work_order = models.ForeignKey(
        "workorders.WorkOrder", on_delete=models.SET_NULL, null=True, blank=True,
        related_name="material_requests", verbose_name="Bağlı iş emri",
    )
    warehouse = models.ForeignKey(
        "warehouses.Warehouse", on_delete=models.PROTECT,
        related_name="material_requests", verbose_name="Talep edilen depo",
    )
    description = models.TextField("Açıklama", blank=True)
    status = models.CharField(
        "Durum", max_length=15, choices=MaterialRequestStatus.choices,
        default=MaterialRequestStatus.WAITING,
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
        related_name="+", verbose_name="Oluşturan",
    )

    class Meta:
        verbose_name = "Malzeme Talebi"
        verbose_name_plural = "Malzeme Talepleri"
        ordering = ["-request_date", "-id"]

    def __str__(self):
        return self.number or f"Talep #{self.pk}"

    def get_absolute_url(self):
        return reverse("materialrequests:detail", args=[self.pk])

    def save(self, *args, **kwargs):
        if not self.number:
            self.number = DocumentSequence.next_number("MTL")
        super().save(*args, **kwargs)

    @property
    def status_css(self):
        return MR_STATUS_CSS.get(self.status, "status-gray")

    @property
    def is_closed(self):
        return self.status in CLOSED_STATUSES

    def recompute_status(self):
        """Verilen miktarlara göre durumu Kısmi/Karşılandı olarak günceller."""
        lines = list(self.lines.all())
        if not lines:
            return
        total_given = sum((l.given_quantity for l in lines), Decimal("0"))
        fully = all(l.given_quantity >= l.requested_quantity for l in lines)
        if fully:
            self.status = MaterialRequestStatus.FULFILLED
        elif total_given > 0:
            self.status = MaterialRequestStatus.PARTIAL
        self.save(update_fields=["status", "updated_at"])


class MaterialRequestLine(models.Model):
    request = models.ForeignKey(MaterialRequest, on_delete=models.CASCADE, related_name="lines")
    product = models.ForeignKey(
        "products.Product", on_delete=models.PROTECT, verbose_name="Malzeme",
    )
    requested_quantity = models.DecimalField("Talep miktarı", max_digits=16, decimal_places=3, default=1)
    given_quantity = models.DecimalField("Verilen miktar", max_digits=16, decimal_places=3, default=0)
    posted_quantity = models.DecimalField("Stoktan düşülen", max_digits=16, decimal_places=3, default=0)
    unit = models.CharField("Birim", max_length=15, blank=True)
    description = models.CharField("Açıklama", max_length=255, blank=True)

    class Meta:
        verbose_name = "Talep Satırı"
        verbose_name_plural = "Talep Satırları"
        ordering = ["id"]

    def __str__(self):
        return f"{self.product} x {self.requested_quantity}"

    @property
    def remaining(self):
        return max(self.requested_quantity - self.given_quantity, Decimal("0"))
