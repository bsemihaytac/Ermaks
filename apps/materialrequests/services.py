"""Malzeme talebi karşılama: stok çıkışı entegrasyonu (sartname 10)."""
from decimal import Decimal

from django.db import transaction

from inventory.models import MovementType
from inventory.services import create_movement


@transaction.atomic
def fulfill_request(mr, given_by_line, user=None):
    """Depo personeli talebi karşılar; verilen miktar kadar STOK ÇIKIŞI yapar.

    given_by_line: {line_id: verilen_toplam_miktar}
    Sadece daha önce düşülmemiş fark (given - posted) stoktan çıkılır.
    Stok yetersizse create_movement ValidationError verir → işlem geri alınır.
    """
    for line in mr.lines.select_related("product").all():
        new_given = given_by_line.get(line.id)
        if new_given is None:
            continue
        new_given = Decimal(str(new_given))
        if new_given < 0:
            new_given = Decimal("0")
        delta = new_given - line.posted_quantity
        if delta > 0:
            create_movement(
                movement_type=MovementType.OUT,
                warehouse=mr.warehouse,
                product=line.product,
                quantity=delta,
                user=user,
                work_order=mr.work_order,
                description=f"Malzeme talebi {mr.number} karşılandı",
            )
            line.posted_quantity = new_given
        line.given_quantity = new_given
        line.save(update_fields=["given_quantity", "posted_quantity"])

    mr.recompute_status()
    return mr
