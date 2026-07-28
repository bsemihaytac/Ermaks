"""Kullanici ve yetki modeli (sartname 3)."""
from django.contrib.auth.models import AbstractUser
from django.db import models


class Role(models.TextChoices):
    MANAGER = "manager", "Yönetici"
    FACTORY_MANAGER = "factory_manager", "Fabrika Sorumlusu"
    WAREHOUSE_STAFF = "warehouse_staff", "Depo Personeli"
    PRODUCTION_STAFF = "production_staff", "Üretim Personeli"


class User(AbstractUser):
    """Rol tabanli ozel kullanici modeli.

    Kullanicilar yalnizca yetkili olduklari fabrikalari gorur (sartname 2, 3).
    Yonetici tum fabrikalari gorur.
    """

    role = models.CharField(
        "Rol",
        max_length=30,
        choices=Role.choices,
        default=Role.PRODUCTION_STAFF,
    )
    phone = models.CharField("Telefon", max_length=30, blank=True)
    title = models.CharField("Görev / Unvan", max_length=100, blank=True)
    is_salesperson = models.BooleanField(
        "Teklif veren", default=False,
        help_text="Tekliflerde 'Teklif Veren' olarak seçilebilir.")
    factories = models.ManyToManyField(
        "factories.Factory",
        blank=True,
        related_name="users",
        verbose_name="Yetkili fabrikalar",
    )

    class Meta:
        verbose_name = "Kullanıcı"
        verbose_name_plural = "Kullanıcılar"

    def __str__(self):
        full = self.get_full_name()
        return full or self.username

    @property
    def name(self):
        """Teklif/PDF uyumlulugu: ad soyad (yoksa kullanici adi)."""
        return self.get_full_name() or self.username

    # --- Rol yardimcilari ---
    @property
    def is_manager(self):
        return self.is_superuser or self.role == Role.MANAGER

    @property
    def is_factory_manager(self):
        return self.role == Role.FACTORY_MANAGER

    @property
    def is_warehouse_staff(self):
        return self.role == Role.WAREHOUSE_STAFF

    @property
    def is_production_staff(self):
        return self.role == Role.PRODUCTION_STAFF

    @property
    def role_label(self):
        return self.get_role_display()

    def accessible_factories(self):
        """Kullanicinin gorebilecegi aktif fabrikalar."""
        from factories.models import Factory

        qs = Factory.objects.all()
        if self.is_manager:
            return qs
        return qs.filter(pk__in=self.factories.values_list("pk", flat=True))

    def can_access_factory(self, factory):
        if self.is_manager:
            return True
        return self.factories.filter(pk=factory.pk).exists()

    # --- Yetki yardimcilari (basit rol bazli) ---
    @property
    def can_manage_stock(self):
        """Stok giris/cikis yapabilir mi?"""
        return self.role in (
            Role.MANAGER,
            Role.FACTORY_MANAGER,
            Role.WAREHOUSE_STAFF,
        ) or self.is_superuser

    @property
    def can_manage_definitions(self):
        """Fabrika/depo/urun tanimlarini yonetebilir mi? (yalniz yonetici)"""
        return self.is_manager


class RolePermission(models.Model):
    """Rol basina ayarlanabilir menu/erisim yetkileri (yonetici duzenler).

    `sections`: o rolun gorebilecegi bolum anahtarlari (accounts.permissions.SECTIONS).
    `can_export`: o rol CSV/Excel disa aktarabilir mi.
    Yonetici (manager) bu tabloya tabi degildir; her zaman tumunu gorur.
    """

    role = models.CharField("Rol", max_length=30, choices=Role.choices, unique=True)
    sections = models.JSONField("Görünür bölümler", default=list, blank=True)
    can_export = models.BooleanField("CSV/Excel dışa aktarabilir", default=False)
    updated_at = models.DateTimeField("Güncellenme", auto_now=True)

    class Meta:
        verbose_name = "Rol Yetkisi"
        verbose_name_plural = "Rol Yetkileri"

    def __str__(self):
        return self.get_role_display()
