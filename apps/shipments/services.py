"""Sevkiyat iş mantığı: sevk edilince stok çıkışı (sartname 11)."""
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from inventory.models import MovementType
from inventory.services import create_movement
from orders.models import OrderStatus

from .models import ShipmentStatus


@transaction.atomic
def create_shipment_from_order(order, user=None):
    """Siparişten sevkiyat oluşturur; satırları sipariş kalan miktarıyla doldurur."""
    from .models import Shipment, ShipmentLine
    shipment = Shipment.objects.create(
        order=order, customer=order.customer, created_by=user,
    )
    for line in order.lines.all():
        if line.product_id is None:
            continue  # açıklamalı satır: sevk edilecek ürün yok
        ShipmentLine.objects.create(
            shipment=shipment, product=line.product,
            order_quantity=line.quantity,
            shipped_quantity=line.remaining_quantity,
            unit=line.unit,
        )
    return shipment


@transaction.atomic
def post_shipment(shipment, user=None):
    """Sevkiyatı 'Sevk edildi' yapar; sevk edilen miktar kadar STOK ÇIKIŞI yapar.

    Depo seçilmemişse veya sevk miktarı 0 ise hata verir.
    Stok yetersizse create_movement ValidationError verir → geri alınır.
    """
    if shipment.stock_posted:
        shipment.status = ShipmentStatus.SHIPPED
        shipment.save(update_fields=["status", "updated_at"])
        return shipment

    if shipment.warehouse_id is None:
        raise ValidationError("Sevk deposu seçilmeden sevkiyat yapılamaz.")

    total = Decimal("0")
    for line in shipment.lines.select_related("product").all():
        delta = line.shipped_quantity - line.posted_quantity
        if delta > 0:
            create_movement(
                movement_type=MovementType.OUT,
                warehouse=shipment.warehouse,
                product=line.product,
                quantity=delta,
                user=user,
                description=f"Sevkiyat {shipment.number} - {shipment.order}",
            )
            line.posted_quantity = line.shipped_quantity
            line.save(update_fields=["posted_quantity"])
        total += line.shipped_quantity

    if total <= 0:
        raise ValidationError("Sevk edilecek miktar girilmemiş.")

    shipment.status = ShipmentStatus.SHIPPED
    shipment.stock_posted = True
    shipment.save(update_fields=["status", "stock_posted", "updated_at"])

    # Siparişi 'Sevk edildi' yap
    shipment.order.status = OrderStatus.SHIPPED
    shipment.order.save(update_fields=["status", "updated_at"])
    return shipment
