"""Makine takibi (sartname 4)."""
from django.conf import settings
from django.db import models
from django.urls import reverse
from django.utils import timezone

from core.models import SoftDeleteModel, TimeStampedModel


class MachineType(models.TextChoices):
    CNC_TORNA = "cnc_torna", "CNC Torna"
    CNC_FREZE = "cnc_freze", "CNC Freze"
    LAZER = "lazer", "Lazer Kesim"
    BUKUM = "bukum", "Büküm Makinesi"
    KAYNAK = "kaynak", "Kaynak Makinesi"
    MONTAJ = "montaj", "Montaj Hattı"
    DIGER = "diger", "Diğer"


class MachineStatus(models.TextChoices):
    RUNNING = "running", "Çalışıyor"
    IDLE = "idle", "Boşta"
    MAINTENANCE = "maintenance", "Bakımda"
    FAULTY = "faulty", "Arızalı"
    DISABLED = "disabled", "Devre dışı"


MACHINE_STATUS_CSS = {
    MachineStatus.RUNNING: "status-green",
    MachineStatus.IDLE: "status-gray",
    MachineStatus.MAINTENANCE: "status-yellow",
    MachineStatus.FAULTY: "status-red",
    MachineStatus.DISABLED: "status-gray",
}


class Machine(TimeStampedModel, SoftDeleteModel):
    name = models.CharField("Makine adı", max_length=150)
    code = models.CharField("Makine kodu", max_length=40, unique=True)
    factory = models.ForeignKey(
        "factories.Factory", on_delete=models.PROTECT,
        related_name="machines", verbose_name="Fabrika",
    )
    machine_type = models.CharField(
        "Makine türü", max_length=20, choices=MachineType.choices, default=MachineType.DIGER
    )
    brand = models.CharField("Marka", max_length=100, blank=True)
    model = models.CharField("Model", max_length=100, blank=True)
    serial_number = models.CharField("Seri numarası", max_length=100, blank=True)
    capacity = models.CharField("Üretim kapasitesi", max_length=100, blank=True)
    status = models.CharField(
        "Durum", max_length=15, choices=MachineStatus.choices, default=MachineStatus.IDLE
    )
    description = models.TextField("Açıklama", blank=True)

    class Meta:
        verbose_name = "Makine"
        verbose_name_plural = "Makineler"
        ordering = ["factory__name", "name"]

    def __str__(self):
        return f"{self.name} ({self.code})"

    def get_absolute_url(self):
        return reverse("machines:detail", args=[self.pk])

    @property
    def status_css(self):
        return MACHINE_STATUS_CSS.get(self.status, "status-gray")

    @property
    def open_maintenance_count(self):
        return self.maintenance_records.filter(is_done=False).count()


class MaintenanceRecord(TimeStampedModel):
    """Bakim ve ariza kaydi (sartname 4)."""

    TYPE_MAINTENANCE = "maintenance"
    TYPE_FAULT = "fault"
    TYPE_CHOICES = [
        (TYPE_MAINTENANCE, "Bakım"),
        (TYPE_FAULT, "Arıza"),
    ]

    machine = models.ForeignKey(
        Machine, on_delete=models.CASCADE, related_name="maintenance_records",
        verbose_name="Makine",
    )
    record_type = models.CharField(
        "Tür", max_length=15, choices=TYPE_CHOICES, default=TYPE_MAINTENANCE
    )
    date = models.DateField("Tarih", default=timezone.localdate)
    description = models.TextField("Açıklama")
    performed_by = models.CharField("İşlemi yapan", max_length=120, blank=True)
    completion_date = models.DateField("Tamamlanma tarihi", null=True, blank=True)
    is_done = models.BooleanField("Tamamlandı", default=False)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
        related_name="+", verbose_name="Kaydeden",
    )

    class Meta:
        verbose_name = "Bakım / Arıza Kaydı"
        verbose_name_plural = "Bakım / Arıza Kayıtları"
        ordering = ["-date", "-id"]

    def __str__(self):
        return f"{self.get_record_type_display()} - {self.machine.name} ({self.date})"

    @property
    def status_label(self):
        return "Tamamlandı" if self.is_done else "Devam ediyor"

    @property
    def status_css(self):
        return "status-green" if self.is_done else "status-yellow"
