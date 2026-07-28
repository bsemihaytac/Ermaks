"""Çalışan (teklif veren personel) modeli.

Sistem giriş kullanicilarindan ayridir; yalniz teklif/belgelerde
"Teklif Veren" olarak adi gecen satis calisanlarini tutar.
"""
from django.db import models

from core.models import SoftDeleteModel, TimeStampedModel


class Employee(TimeStampedModel, SoftDeleteModel):
    name = models.CharField("Ad Soyad", max_length=150)
    title = models.CharField("Görev / Unvan", max_length=100, blank=True)
    phone = models.CharField("Telefon", max_length=30, blank=True)
    email = models.EmailField("E-posta", blank=True)
    is_active = models.BooleanField("Aktif", default=True)

    class Meta:
        verbose_name = "Çalışan"
        verbose_name_plural = "Çalışanlar"
        ordering = ["name"]

    def __str__(self):
        return self.name
