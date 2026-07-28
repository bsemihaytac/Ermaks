"""Stok hareketi is mantigi.

Tum stok degisiklikleri bu katmandan gecer; boylece stok asla eksiye
dusmez (sartname 5, 21/7) ve belge numarasi otomatik uretilir (sartname 17).
"""
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.db import transaction

from core.models import DocumentSequence

from .models import MovementType, StockItem, StockMovement

# Depoya giren / cikan hareket turleri
INBOUND_TYPES = {MovementType.IN, MovementType.PRODUCTION_IN}
OUTBOUND_TYPES = {MovementType.OUT, MovementType.PRODUCTION_OUT}


def _locked_item(warehouse, product):
    """Stok kalemini satir kilidiyle getirir/olusturur (es zamanlilik guvenli)."""
    item, _ = StockItem.objects.select_for_update().get_or_create(
        warehouse=warehouse, product=product, defaults={"quantity": Decimal("0")}
    )
    return item


def _add(warehouse, product, amount):
    item = _locked_item(warehouse, product)
    item.quantity = item.quantity + amount
    item.save(update_fields=["quantity", "updated_at"])
    return item


def _remove(warehouse, product, amount):
    item = _locked_item(warehouse, product)
    if item.quantity < amount:
        raise ValidationError(
            f"Yetersiz stok: '{product}' deposunda {item.quantity} mevcut, "
            f"{amount} çıkış yapılamaz. Stok eksiye düşürülemez."
        )
    item.quantity = item.quantity - amount
    item.save(update_fields=["quantity", "updated_at"])
    return item


@transaction.atomic
def create_movement(
    *,
    movement_type,
    warehouse,
    product,
    quantity,
    user=None,
    target_warehouse=None,
    description="",
    document=None,
    number=None,
    work_order=None,
):
    """Bir stok hareketi olusturur ve stok miktarlarini gunceller.

    ADJUST (sayim duzeltmesi) icin `quantity` sayilan YENI mutlak miktardir;
    diger turlerde islenen miktardir. Miktar pozitif olmalidir (adjust haric).
    """
    quantity = Decimal(str(quantity))

    if movement_type != MovementType.ADJUST and quantity <= 0:
        raise ValidationError("Miktar sıfırdan büyük olmalıdır.")

    if movement_type == MovementType.TRANSFER:
        if target_warehouse is None:
            raise ValidationError("Transfer için hedef depo seçilmelidir.")
        if target_warehouse.pk == warehouse.pk:
            raise ValidationError("Kaynak ve hedef depo aynı olamaz.")

    # --- Stok etkisini uygula ---
    if movement_type in INBOUND_TYPES:
        _add(warehouse, product, quantity)
    elif movement_type in OUTBOUND_TYPES:
        _remove(warehouse, product, quantity)
    elif movement_type == MovementType.TRANSFER:
        _remove(warehouse, product, quantity)
        _add(target_warehouse, product, quantity)
    elif movement_type == MovementType.ADJUST:
        item = _locked_item(warehouse, product)
        if quantity < 0:
            raise ValidationError("Sayım miktarı negatif olamaz.")
        # Fark kadar hareket kaydedilir; miktar sayilan degere ayarlanir
        delta = quantity - item.quantity
        item.quantity = quantity
        item.save(update_fields=["quantity", "updated_at"])
        quantity = delta  # kayitta uygulanan fark saklanir
    else:
        raise ValidationError("Geçersiz hareket türü.")

    if number is None:
        number = DocumentSequence.next_number("STK")

    movement = StockMovement.objects.create(
        number=number,
        movement_type=movement_type,
        factory=warehouse.factory,
        warehouse=warehouse,
        target_warehouse=target_warehouse,
        product=product,
        quantity=quantity,
        unit=product.unit,
        description=description,
        document=document,
        work_order=work_order,
        created_by=user if (user and user.is_authenticated) else None,
    )
    return movement
