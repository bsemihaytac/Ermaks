"""Teklif hesaplama ve donusum testleri."""
from decimal import Decimal

from django.test import TestCase
from django.utils import timezone

from customers.models import Customer
from products.models import Product, ProductType, Unit
from .models import Quote, QuoteLine, QuoteStatus
from .pdf import generate_quote_pdf


class QuoteTests(TestCase):
    def setUp(self):
        self.customer = Customer.objects.create(name="Müşteri", code="M1")
        self.product = Product.objects.create(
            code="P1", name="Ürün", unit=Unit.PIECE, product_type=ProductType.FINISHED
        )
        self.quote = Quote.objects.create(
            customer=self.customer, quote_date=timezone.localdate(), tax_rate=20
        )
        QuoteLine.objects.create(quote=self.quote, description="A", quantity=10, unit_price=100)
        QuoteLine.objects.create(quote=self.quote, description="B", quantity=5, unit_price=50)

    def test_number_auto_generated(self):
        self.assertTrue(self.quote.number.startswith("ERM-"))

    def test_totals(self):
        self.assertEqual(self.quote.subtotal, Decimal("1250.00"))
        self.assertEqual(self.quote.tax_amount, Decimal("250.00"))
        self.assertEqual(self.quote.grand_total, Decimal("1500.00"))

    def test_discount_applied_before_tax(self):
        self.quote.discount = Decimal("250")
        self.quote.save()
        self.assertEqual(self.quote.taxable_amount, Decimal("1000.00"))
        self.assertEqual(self.quote.grand_total, Decimal("1200.00"))

    def test_can_convert_only_when_approved(self):
        self.assertFalse(self.quote.can_convert)
        self.quote.status = QuoteStatus.APPROVED
        self.quote.save()
        self.assertTrue(self.quote.can_convert)

    def test_pdf_generation(self):
        data = generate_quote_pdf(self.quote)
        self.assertTrue(data.startswith(b"%PDF-"))
        self.assertGreater(len(data), 1000)
