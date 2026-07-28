"""İş emri iş mantığı: tamamlanınca stok entegrasyonu (sartname 9)."""
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from inventory.models import MovementType
from inventory.services import create_movement

from .models import WorkOrderStatus


@transaction.atomic
def complete_work_order(work_order, user=None):
    """İş emrini tamamlar; mamul stok girişi + malzeme stok çıkışı yapar.

    - Üretilen miktar 0 ise planlanan miktar kullanılır.
    - Mamul deposu seçilmemişse hata verir.
    - Malzeme stoğu yetersizse (create_movement) hata fırlatır ve işlem geri alınır.
    - stock_posted ile çift kayıt engellenir.
    """
    if work_order.stock_posted:
        # Zaten işlendi; sadece durumu güncelle
        work_order.status = WorkOrderStatus.COMPLETED
        work_order.save(update_fields=["status", "updated_at"])
        return work_order

    qty = work_order.produced_quantity or work_order.planned_quantity
    if qty <= 0:
        raise ValidationError("Üretilen miktar sıfırdan büyük olmalıdır.")
    if work_order.target_warehouse_id is None:
        raise ValidationError("Mamul deposu seçilmeden iş emri tamamlanamaz.")

    # 1) Kullanılan malzemeleri stoktan düş (üretime malzeme çıkışı)
    for mat in work_order.materials.select_related("product", "source_warehouse").all():
        if mat.source_warehouse_id is None:
            raise ValidationError(f"'{mat.product}' için kaynak depo seçilmemiş.")
        create_movement(
            movement_type=MovementType.PRODUCTION_OUT,
            warehouse=mat.source_warehouse,
            product=mat.product,
            quantity=mat.quantity,
            user=user,
            work_order=work_order,
            description=f"İş emri {work_order.number} - malzeme çıkışı",
        )

    # 2) Üretilen mamulü hedef depoya stok girişi yap
    create_movement(
        movement_type=MovementType.PRODUCTION_IN,
        warehouse=work_order.target_warehouse,
        product=work_order.product,
        quantity=qty,
        user=user,
        work_order=work_order,
        description=f"İş emri {work_order.number} - mamul girişi",
    )

    # 3) Bağlı sipariş satırının tamamlanan miktarını güncelle
    if work_order.source_order_id:
        line = work_order.source_order.lines.filter(product=work_order.product).first()
        if line:
            line.completed_quantity = min(
                line.completed_quantity + qty, line.quantity
            )
            line.save(update_fields=["completed_quantity"])

    work_order.produced_quantity = qty
    work_order.status = WorkOrderStatus.COMPLETED
    work_order.completion_date = timezone.localdate()
    work_order.stock_posted = True
    work_order.save(update_fields=[
        "produced_quantity", "status", "completion_date", "stock_posted", "updated_at"
    ])
    return work_order
