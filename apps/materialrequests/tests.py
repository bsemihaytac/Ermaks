"""Malzeme talebi + karşılama (stok çıkışı) testleri."""
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.test import TestCase

from factories.models import Factory
from warehouses.models import Warehouse
from products.models import Product, ProductType, Unit
from inventory.models import MovementType, StockItem
from inventory.services import create_movement
from .models import MaterialRequest, MaterialRequestLine, MaterialRequestStatus
from .services import fulfill_request


class MaterialRequestTests(TestCase):
    def setUp(self):
        self.factory = Factory.objects.create(name="F1", code="F1")
        self.wh = Warehouse.objects.create(name="Ham", code="F1-H", factory=self.factory)
        self.p = Product.objects.create(code="H1", name="Hammadde", unit=Unit.KG, product_type=ProductType.RAW)
        create_movement(movement_type=MovementType.IN, warehouse=self.wh, product=self.p, quantity=100)
        self.mr = MaterialRequest.objects.create(factory=self.factory, warehouse=self.wh)
        self.line = MaterialRequestLine.objects.create(
            request=self.mr, product=self.p, requested_quantity=40)

    def _stock(self):
        item = StockItem.objects.filter(warehouse=self.wh, product=self.p).first()
        return item.quantity if item else Decimal("0")

    def test_number_generated(self):
        self.assertTrue(self.mr.number.startswith("MTL-"))

    def test_full_fulfillment_deducts_stock(self):
        fulfill_request(self.mr, {self.line.id: 40})
        self.mr.refresh_from_db(); self.line.refresh_from_db()
        self.assertEqual(self._stock(), Decimal("60"))  # 100 - 40
        self.assertEqual(self.line.given_quantity, Decimal("40"))
        self.assertEqual(self.mr.status, MaterialRequestStatus.FULFILLED)

    def test_partial_then_complete(self):
        fulfill_request(self.mr, {self.line.id: 15})
        self.mr.refresh_from_db()
        self.assertEqual(self.mr.status, MaterialRequestStatus.PARTIAL)
        self.assertEqual(self._stock(), Decimal("85"))
        # kalan 25 daha ver -> toplam 40, stok yalniz 25 daha duser
        fulfill_request(self.mr, {self.line.id: 40})
        self.mr.refresh_from_db()
        self.assertEqual(self._stock(), Decimal("60"))
        self.assertEqual(self.mr.status, MaterialRequestStatus.FULFILLED)

    def test_insufficient_stock_blocks(self):
        with self.assertRaises(ValidationError):
            fulfill_request(self.mr, {self.line.id: 500})
        self.assertEqual(self._stock(), Decimal("100"))  # değişmedi
