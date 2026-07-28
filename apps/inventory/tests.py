"""Stok is mantigi testleri."""
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.test import TestCase

from accounts.models import Role, User
from factories.models import Factory
from warehouses.models import Warehouse, WarehouseType
from products.models import Product, ProductType, Unit
from inventory.models import MovementType, StockItem
from inventory.services import create_movement


class StockServiceTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user("test", password="x", role=Role.MANAGER)
        self.factory = Factory.objects.create(name="F1", code="F1")
        self.wh1 = Warehouse.objects.create(name="Ana", code="F1-1", factory=self.factory)
        self.wh2 = Warehouse.objects.create(name="Yedek", code="F1-2", factory=self.factory)
        self.product = Product.objects.create(
            code="P1", name="Ürün 1", unit=Unit.PIECE,
            product_type=ProductType.RAW, min_stock=Decimal("10"),
        )

    def _qty(self, wh):
        item = StockItem.objects.filter(warehouse=wh, product=self.product).first()
        return item.quantity if item else Decimal("0")

    def test_stock_in_increases_quantity(self):
        create_movement(movement_type=MovementType.IN, warehouse=self.wh1,
                        product=self.product, quantity=100, user=self.user)
        self.assertEqual(self._qty(self.wh1), Decimal("100"))

    def test_stock_out_decreases_quantity(self):
        create_movement(movement_type=MovementType.IN, warehouse=self.wh1,
                        product=self.product, quantity=100, user=self.user)
        create_movement(movement_type=MovementType.OUT, warehouse=self.wh1,
                        product=self.product, quantity=30, user=self.user)
        self.assertEqual(self._qty(self.wh1), Decimal("70"))

    def test_stock_cannot_go_negative(self):
        """Stok eksiye dusememeli (sartname 5)."""
        with self.assertRaises(ValidationError):
            create_movement(movement_type=MovementType.OUT, warehouse=self.wh1,
                            product=self.product, quantity=5, user=self.user)
        self.assertEqual(self._qty(self.wh1), Decimal("0"))

    def test_transfer_moves_stock(self):
        create_movement(movement_type=MovementType.IN, warehouse=self.wh1,
                        product=self.product, quantity=50, user=self.user)
        create_movement(movement_type=MovementType.TRANSFER, warehouse=self.wh1,
                        target_warehouse=self.wh2, product=self.product,
                        quantity=20, user=self.user)
        self.assertEqual(self._qty(self.wh1), Decimal("30"))
        self.assertEqual(self._qty(self.wh2), Decimal("20"))

    def test_transfer_requires_target(self):
        with self.assertRaises(ValidationError):
            create_movement(movement_type=MovementType.TRANSFER, warehouse=self.wh1,
                            product=self.product, quantity=1, user=self.user)

    def test_adjust_sets_absolute_quantity(self):
        create_movement(movement_type=MovementType.IN, warehouse=self.wh1,
                        product=self.product, quantity=100, user=self.user)
        create_movement(movement_type=MovementType.ADJUST, warehouse=self.wh1,
                        product=self.product, quantity=80, user=self.user)
        self.assertEqual(self._qty(self.wh1), Decimal("80"))

    def test_document_number_is_generated(self):
        m = create_movement(movement_type=MovementType.IN, warehouse=self.wh1,
                            product=self.product, quantity=1, user=self.user)
        self.assertTrue(m.number.startswith("STK-"))


class FactoryAccessTests(TestCase):
    def test_non_manager_sees_only_assigned_factories(self):
        f1 = Factory.objects.create(name="F1", code="F1")
        f2 = Factory.objects.create(name="F2", code="F2")
        user = User.objects.create_user("op", password="x", role=Role.WAREHOUSE_STAFF)
        user.factories.set([f1])
        accessible = list(user.accessible_factories())
        self.assertIn(f1, accessible)
        self.assertNotIn(f2, accessible)

    def test_manager_sees_all_factories(self):
        f1 = Factory.objects.create(name="F1", code="F1")
        f2 = Factory.objects.create(name="F2", code="F2")
        manager = User.objects.create_user("mgr", password="x", role=Role.MANAGER)
        accessible = list(manager.accessible_factories())
        self.assertIn(f1, accessible)
        self.assertIn(f2, accessible)
