"""İş emri + üretim-stok entegrasyonu testleri."""
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.test import TestCase

from factories.models import Factory
from warehouses.models import Warehouse
from products.models import Product, ProductType, Unit
from inventory.models import MovementType, StockItem
from inventory.services import create_movement
from .models import WorkOrder, WorkOrderMaterial, WorkOrderStatus
from .services import complete_work_order


class WorkOrderStockTests(TestCase):
    def setUp(self):
        self.factory = Factory.objects.create(name="F1", code="F1")
        self.wh_mamul = Warehouse.objects.create(name="Mamul", code="F1-M", factory=self.factory)
        self.wh_ham = Warehouse.objects.create(name="Hammadde", code="F1-H", factory=self.factory)
        self.mamul = Product.objects.create(code="M1", name="Mamul", unit=Unit.PIECE, product_type=ProductType.FINISHED)
        self.hammadde = Product.objects.create(code="H1", name="Hammadde", unit=Unit.KG, product_type=ProductType.RAW)
        # hammadde stogu ekle
        create_movement(movement_type=MovementType.IN, warehouse=self.wh_ham,
                        product=self.hammadde, quantity=100)
        self.wo = WorkOrder.objects.create(
            product=self.mamul, planned_quantity=10, produced_quantity=10,
            factory=self.factory, target_warehouse=self.wh_mamul,
            status=WorkOrderStatus.IN_PRODUCTION,
        )
        WorkOrderMaterial.objects.create(work_order=self.wo, product=self.hammadde,
                                         quantity=30, source_warehouse=self.wh_ham)

    def _qty(self, wh, product):
        item = StockItem.objects.filter(warehouse=wh, product=product).first()
        return item.quantity if item else Decimal("0")

    def test_number_generated(self):
        self.assertTrue(self.wo.number.startswith("ISE-"))

    def test_completion_posts_stock(self):
        complete_work_order(self.wo)
        self.wo.refresh_from_db()
        self.assertEqual(self.wo.status, WorkOrderStatus.COMPLETED)
        self.assertTrue(self.wo.stock_posted)
        # mamul 10 giris
        self.assertEqual(self._qty(self.wh_mamul, self.mamul), Decimal("10"))
        # hammadde 30 dusuldu -> 70 kaldi
        self.assertEqual(self._qty(self.wh_ham, self.hammadde), Decimal("70"))

    def test_double_completion_no_double_stock(self):
        complete_work_order(self.wo)
        complete_work_order(self.wo)  # tekrar
        self.assertEqual(self._qty(self.wh_mamul, self.mamul), Decimal("10"))
        self.assertEqual(self._qty(self.wh_ham, self.hammadde), Decimal("70"))

    def test_insufficient_material_blocks(self):
        WorkOrderMaterial.objects.create(work_order=self.wo, product=self.hammadde,
                                         quantity=1000, source_warehouse=self.wh_ham)
        with self.assertRaises(ValidationError):
            complete_work_order(self.wo)
        self.wo.refresh_from_db()
        # islem geri alindi: tamamlanmadi, stok degismedi
        self.assertFalse(self.wo.stock_posted)
        self.assertEqual(self._qty(self.wh_mamul, self.mamul), Decimal("0"))
        self.assertEqual(self._qty(self.wh_ham, self.hammadde), Decimal("100"))

    def test_requires_target_warehouse(self):
        self.wo.target_warehouse = None
        self.wo.save()
        with self.assertRaises(ValidationError):
            complete_work_order(self.wo)
