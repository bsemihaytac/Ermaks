"""Ortak yardimci fonksiyonlar: islem gecmisi kaydi ve model->dict."""
from django.db import models
import json

from .middleware import get_current_user
from .models import AuditLog


def model_to_dict_safe(instance, fields=None):
    """Modeli JSON'a uygun (duz tiplerden olusan) bir sozluge cevirir.

    AuditLog.new_value/old_value alanlari varsayilan JSON encoder ile
    kaydedildiginden datetime/Decimal gibi degerler string'e cevrilir.
    """
    data = {}
    for field in instance._meta.fields:
        if fields and field.name not in fields:
            continue
        if isinstance(field, models.FileField):
            value = instance.__dict__.get(field.attname)
            value = str(value) if value else None
        else:
            value = getattr(instance, field.attname, None)
        try:
            json.dumps(value)
        except TypeError:
            value = str(value)
        data[field.name] = value
    return data


def log_action(action, instance, old_value=None, new_value=None, user=None):
    """Bir islem gecmisi kaydi olusturur."""
    if user is None:
        user = get_current_user()
    if user is not None and not getattr(user, "is_authenticated", False):
        user = None
    return AuditLog.objects.create(
        user=user,
        action=action,
        model_name=instance._meta.verbose_name.title(),
        object_id=str(getattr(instance, "pk", "")),
        object_repr=str(instance)[:255],
        old_value=old_value,
        new_value=new_value,
    )


def log_system_action(action, model_name, object_repr="", new_value=None,
                      old_value=None, user=None):
    """Model örneği olmayan sistem işlemleri için işlem geçmişi kaydı (ör. yedekleme)."""
    if user is None:
        user = get_current_user()
    if user is not None and not getattr(user, "is_authenticated", False):
        user = None
    return AuditLog.objects.create(
        user=user,
        action=action,
        model_name=model_name,
        object_repr=str(object_repr)[:255],
        old_value=old_value,
        new_value=new_value,
    )
