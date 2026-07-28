"""Musteri karti (sartname 6). Yalniz musteri/teklif takibi; muhasebe yok."""
from django.db import models
from django.urls import reverse

from core.models import SoftDeleteModel, TimeStampedModel


class Customer(TimeStampedModel, SoftDeleteModel):
    name = models.CharField("Firma adı", max_length=200)
    code = models.CharField("Müşteri kodu", max_length=30, unique=True)
    contact_person = models.CharField("Yetkili kişi", max_length=120, blank=True)
    phone = models.CharField("Telefon", max_length=30, blank=True)
    email = models.EmailField("E-posta", blank=True)
    address = models.TextField("Adres", blank=True)
    tax_office = models.CharField("Vergi dairesi", max_length=120, blank=True)
    tax_number = models.CharField("Vergi numarası", max_length=30, blank=True)
    description = models.TextField("Açıklama", blank=True)
    is_active = models.BooleanField("Aktif", default=True)

    class Meta:
        verbose_name = "Müşteri"
        verbose_name_plural = "Müşteriler"
        ordering = ["name"]

    def __str__(self):
        return f"{self.name} ({self.code})"

    def get_absolute_url(self):
        return reverse("customers:detail", args=[self.pk])
