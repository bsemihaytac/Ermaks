"""Sipariş iş mantığı."""
from django.db import transaction
from django.utils import timezone

from .models import Order, OrderLine


@transaction.atomic
def create_order_from_quote(quote, user=None):
    """Onaylanan tekliften otomatik sipariş oluşturur.

    Sipariş numarası BOŞ bırakılır (müşteri kendi sipariş no'sunu verir → manuel).
    Teklif zaten bir siparişe bağlıysa mevcut siparişi döndürür.
    """
    existing = quote.orders.first()
    if existing is not None:
        return existing

    order = Order.objects.create(
        customer=quote.customer,
        order_date=timezone.localdate(),
        source_quote=quote,
        description=f"{quote.number} numaralı tekliften otomatik oluşturuldu.",
        created_by=user if (user and user.is_authenticated) else None,
    )
    for line in quote.lines.all():
        OrderLine.objects.create(
            order=order,
            product=line.product,
            description=line.description,
            quantity=line.quantity,
            unit=line.unit,
        )
    return order
