"""Cekirdek modeller: soyut temel siniflar, belge numaralandirma,
islem gecmisi (audit log) ve dosya ekleri."""
from django.conf import settings
from django.contrib.contenttypes.fields import GenericForeignKey
from django.contrib.contenttypes.models import ContentType
from django.db import models, transaction
from django.utils import timezone


class TimeStampedModel(models.Model):
    """Olusturma/guncelleme zamani ve olusturan kullaniciyi tutar."""

    created_at = models.DateTimeField("Oluşturulma", auto_now_add=True)
    updated_at = models.DateTimeField("Güncellenme", auto_now=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="+",
        verbose_name="Oluşturan",
    )

    class Meta:
        abstract = True


class SoftDeleteQuerySet(models.QuerySet):
    def active(self):
        return self.filter(is_deleted=False)

    def delete(self):
        # Toplu silmede de yumusak silme uygula
        return super().update(is_deleted=True, deleted_at=timezone.now())


class SoftDeleteManager(models.Manager):
    """Varsayilan olarak silinmemis kayitlari dondurur."""

    def get_queryset(self):
        return SoftDeleteQuerySet(self.model, using=self._db).filter(is_deleted=False)


class AllObjectsManager(models.Manager):
    def get_queryset(self):
        return SoftDeleteQuerySet(self.model, using=self._db)


class SoftDeleteModel(models.Model):
    """Kayitlar tamamen silinmez; pasif/silindi durumuna gecer (sartname 15)."""

    is_deleted = models.BooleanField("Silindi", default=False, db_index=True)
    deleted_at = models.DateTimeField("Silinme tarihi", null=True, blank=True)

    objects = SoftDeleteManager()
    all_objects = AllObjectsManager()

    class Meta:
        abstract = True

    def delete(self, using=None, keep_parents=False, hard=False):
        if hard:
            return super().delete(using=using, keep_parents=keep_parents)
        self.is_deleted = True
        self.deleted_at = timezone.now()
        self.save(update_fields=["is_deleted", "deleted_at"])
        return (1, {self._meta.label: 1})

    def restore(self):
        self.is_deleted = False
        self.deleted_at = None
        self.save(update_fields=["is_deleted", "deleted_at"])


class DocumentSequence(models.Model):
    """Yillik sifirlanan otomatik belge numaralari (sartname 17).

    Ornek: TKL-2026-0001, SPR-2026-0001
    """

    prefix = models.CharField("Önek", max_length=10)
    year = models.PositiveIntegerField("Yıl")
    last_number = models.PositiveIntegerField("Son numara", default=0)

    class Meta:
        verbose_name = "Belge Sıra Numarası"
        verbose_name_plural = "Belge Sıra Numaraları"
        unique_together = ("prefix", "year")

    def __str__(self):
        return f"{self.prefix}-{self.year}: {self.last_number}"

    @classmethod
    def next_number(cls, prefix, year=None):
        """Bir sonraki belge numarasini uretir; es zamanli erisimde
        satir kilidi (select_for_update) ile cakismalari onler."""
        if year is None:
            year = timezone.now().year
        with transaction.atomic():
            seq, _ = cls.objects.select_for_update().get_or_create(
                prefix=prefix, year=year
            )
            seq.last_number += 1
            seq.save(update_fields=["last_number"])
            return f"{prefix}-{year}-{seq.last_number:04d}"

    @classmethod
    def next_value(cls, prefix, year=None):
        """Bir sonraki sira sayisini (tam sayi) dondurur; ozel format icin."""
        if year is None:
            year = timezone.now().year
        with transaction.atomic():
            seq, _ = cls.objects.select_for_update().get_or_create(
                prefix=prefix, year=year
            )
            seq.last_number += 1
            seq.save(update_fields=["last_number"])
            return seq.last_number


class AuditLog(models.Model):
    """Onemli islemlerin kaydi (sartname 15)."""

    ACTION_CREATE = "create"
    ACTION_UPDATE = "update"
    ACTION_DELETE = "delete"
    ACTION_CHOICES = [
        (ACTION_CREATE, "Oluşturma"),
        (ACTION_UPDATE, "Güncelleme"),
        (ACTION_DELETE, "Silme"),
    ]

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        verbose_name="Kullanıcı",
    )
    timestamp = models.DateTimeField("Tarih", default=timezone.now, db_index=True)
    action = models.CharField("İşlem", max_length=20, choices=ACTION_CHOICES)
    model_name = models.CharField("Kayıt türü", max_length=100)
    object_id = models.CharField("Kayıt", max_length=100, blank=True)
    object_repr = models.CharField("Kayıt açıklaması", max_length=255, blank=True)
    old_value = models.JSONField("Eski değer", null=True, blank=True)
    new_value = models.JSONField("Yeni değer", null=True, blank=True)

    class Meta:
        verbose_name = "İşlem Kaydı"
        verbose_name_plural = "İşlem Geçmişi"
        ordering = ["-timestamp"]

    def __str__(self):
        return f"{self.get_action_display()} - {self.model_name} ({self.object_repr})"


def upload_to_attachments(instance, filename):
    return f"ekler/{instance.content_type.model}/{instance.object_id}/{filename}"


class Attachment(TimeStampedModel):
    """Kayitlara eklenen dosyalar (sartname 14).

    GenericForeignKey ile teklif, siparis, is emri vb. tum kayitlara baglanir.
    """

    content_type = models.ForeignKey(ContentType, on_delete=models.CASCADE)
    object_id = models.CharField(max_length=100)
    content_object = GenericForeignKey("content_type", "object_id")

    file = models.FileField("Dosya", upload_to=upload_to_attachments)
    original_name = models.CharField("Dosya adı", max_length=255, blank=True)
    description = models.CharField("Açıklama", max_length=255, blank=True)

    class Meta:
        verbose_name = "Dosya Eki"
        verbose_name_plural = "Dosya Ekleri"
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["content_type", "object_id"])]

    def __str__(self):
        return self.original_name or self.file.name
