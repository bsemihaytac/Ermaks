"""Sevkiyat + stok çıkışı testleri."""
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.test import TestCase

from customers.models import Customer
from factories.models import Factory
from warehouses.models import Warehouse
from products.models import Product, ProductType, Unit
from inventory.models import MovementType, StockItem
from inventory.services import create_movement
from orders.models import Order, OrderLine, OrderStatus
from .models import Shipment, ShipmentStatus
from .services import create_shipment_from_order, post_shipment


class ShipmentTests(TestCase):
    def setUp(self):
        self.factory = Factory.objects.create(name="F1", code="F1")
        self.wh = Warehouse.objects.create(name="Mamul", code="F1-M", factory=self.factory)
        self.customer = Customer.objects.create(name="M", code="M1")
        self.product = Product.objects.create(code="P1", name="Mamul", unit=Unit.PIECE, product_type=ProductType.FINISHED)
        create_movement(movement_type=MovementType.IN, warehouse=self.wh, product=self.product, quantity=100)
        self.order = Order.objects.create(customer=self.customer, order_date="2026-07-01")
        OrderLine.objects.create(order=self.order, product=self.product, quantity=40, unit="Adet")

    def _stock(self):
        item = StockItem.objects.filter(warehouse=self.wh, product=self.product).first()
        return item.quantity if item else Decimal("0")

    def test_create_from_order(self):
        s = create_shipment_from_order(self.order)
        self.assertTrue(s.number.startswith("SVK-"))
        self.assertEqual(s.customer_id, self.customer.pk)
        self.assertEqual(s.lines.count(), 1)
        self.assertEqual(s.lines.first().shipped_quantity, Decimal("40"))

    def test_post_deducts_stock_and_ships_order(self):
        s = create_shipment_from_order(self.order)
        s.warehouse = self.wh
        s.save()
        post_shipment(s)
        s.refresh_from_db(); self.order.refresh_from_db()
        self.assertEqual(self._stock(), Decimal("60"))  # 100 - 40
        self.assertEqual(s.status, ShipmentStatus.SHIPPED)
        self.assertEqual(self.order.status, OrderStatus.SHIPPED)

    def test_requires_warehouse(self):
        s = create_shipment_from_order(self.order)
        with self.assertRaises(ValidationError):
            post_shipment(s)

    def test_insufficient_stock_blocks(self):
        s = create_shipment_from_order(self.order)
        s.warehouse = self.wh
        s.lines.update(shipped_quantity=500)
        s.save()
        with self.assertRaises(ValidationError):
            post_shipment(s)
        self.assertEqual(self._stock(), Decimal("100"))
