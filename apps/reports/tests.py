"""Rapor builder'ları için smoke + veri testleri."""
from datetime import timedelta

from django.test import TestCase
from django.utils import timezone

from customers.models import Customer
from factories.models import Factory
from warehouses.models import Warehouse
from products.models import Product, ProductType, Unit
from inventory.models import MovementType
from inventory.services import create_movement
from orders.models import Order, OrderLine, OrderStatus

from .exports import report_to_xlsx
from .registry import REPORTS, REPORTS_BY_SLUG


class ReportSmokeTests(TestCase):
    """Her rapor boş parametreyle hatasız çalışmalı ve beklenen anahtarları döndürmeli."""

    def test_all_reports_build_empty(self):
        params = {"start": None, "end": None, "factory": None,
                  "warehouse": None, "status": None}
        for r in REPORTS:
            data = r["build"](params)
            self.assertIn("columns", data, r["slug"])
            self.assertIn("rows", data, r["slug"])
            self.assertIsInstance(data["columns"], list)
            self.assertIsInstance(data["rows"], list)
            # her satır sütun sayısı kadar hücre içermeli
            for row in data["rows"]:
                self.assertEqual(len(row), len(data["columns"]), r["slug"])

    def test_all_reports_export_empty(self):
        params = {"start": None, "end": None, "factory": None,
                  "warehouse": None, "status": None}
        for r in REPORTS:
            data = r["build"](params)
            content = report_to_xlsx(r["title"], data["columns"], data["rows"],
                                     summary=data.get("summary"))
            self.assertTrue(content and len(content) > 0, r["slug"])


class ReportDataTests(TestCase):
    def setUp(self):
        self.factory = Factory.objects.create(name="F1", code="F1")
        self.wh = Warehouse.objects.create(name="Ana", code="F1-A", factory=self.factory)
        self.customer = Customer.objects.create(name="Müşteri", code="M1")
        self.product = Product.objects.create(
            code="P1", name="Ürün", unit=Unit.PIECE,
            product_type=ProductType.RAW, min_stock=50)
        create_movement(movement_type=MovementType.IN, warehouse=self.wh,
                        product=self.product, quantity=10)  # 10 < 50 => kritik

    def test_stock_status_flags_critical(self):
        data = REPORTS_BY_SLUG["stok-durumu"]["build"](
            {"start": None, "end": None, "factory": None, "warehouse": None, "status": None})
        self.assertEqual(len(data["rows"]), 1)
        self.assertEqual(data["rows"][0][-1], "KRİTİK")

    def test_overdue_orders_detects_late(self):
        past = timezone.localdate() - timedelta(days=5)
        Order.objects.create(customer=self.customer, order_date=past,
                             deadline=past, status=OrderStatus.PLANNED)
        data = REPORTS_BY_SLUG["geciken-siparisler"]["build"](
            {"start": None, "end": None, "factory": None, "warehouse": None, "status": None})
        self.assertEqual(len(data["rows"]), 1)
        self.assertIn("gün", data["rows"][0][4])

    def test_stock_movements_totals(self):
        data = REPORTS_BY_SLUG["stok-hareketleri"]["build"](
            {"start": None, "end": None, "factory": None, "warehouse": None, "status": None})
        # özet: giriş 10 olmalı
        summary = dict(data["summary"])
        self.assertEqual(summary["Toplam giriş"], "10")
