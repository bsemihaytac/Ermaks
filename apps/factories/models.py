"""Fabrika modeli (sartname 2)."""
from django.db import models
from django.urls import reverse

from core.models import SoftDeleteModel, TimeStampedModel


class Factory(TimeStampedModel, SoftDeleteModel):
    name = models.CharField("Fabrika adı", max_length=150)
    code = models.CharField("Fabrika kodu", max_length=30, unique=True)
    address = models.TextField("Adres", blank=True)
    authorized_person = models.CharField("Yetkili kişi", max_length=120, blank=True)
    phone = models.CharField("Telefon", max_length=30, blank=True)
    is_active = models.BooleanField("Aktif", default=True)

    class Meta:
        verbose_name = "Fabrika"
        verbose_name_plural = "Fabrikalar"
        ordering = ["name"]

    def __str__(self):
        return f"{self.name} ({self.code})"

    def get_absolute_url(self):
        return reverse("factories:detail", args=[self.pk])
