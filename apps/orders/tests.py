"""Siparis testleri: tamamlanma orani, numara, gecikme."""
from datetime import timedelta

from django.test import TestCase
from django.utils import timezone

from customers.models import Customer
from quotes.models import Quote, QuoteLine
from .models import Order, OrderLine, OrderStatus
from .services import create_order_from_quote


class OrderTests(TestCase):
    def setUp(self):
        self.customer = Customer.objects.create(name="Müşteri", code="M1")
        self.order = Order.objects.create(
            customer=self.customer, order_date=timezone.localdate(),
            status=OrderStatus.IN_PRODUCTION,
        )
        OrderLine.objects.create(order=self.order, description="A", quantity=100, completed_quantity=40)
        OrderLine.objects.create(order=self.order, description="B", quantity=100, completed_quantity=10)

    def test_number_is_manual_blank(self):
        # Sipariş no manuel; verilmezse boş (None) kalır
        self.assertIsNone(self.order.number)

    def test_order_from_quote(self):
        q = Quote.objects.create(customer=self.customer, quote_date=timezone.localdate())
        QuoteLine.objects.create(quote=q, description="X", quantity=5, unit_price=10)
        order = create_order_from_quote(q)
        self.assertEqual(order.source_quote_id, q.pk)
        self.assertEqual(order.customer_id, self.customer.pk)
        self.assertEqual(order.lines.count(), 1)
        # aynı tekliften ikinci kez çağırınca yeni sipariş oluşmaz
        self.assertEqual(create_order_from_quote(q).pk, order.pk)

    def test_completion_percent(self):
        # (40 + 10) / (100 + 100) = %25
        self.assertEqual(self.order.completion_percent, 25)

    def test_remaining_quantity(self):
        line = self.order.lines.first()
        self.assertEqual(line.remaining_quantity, 60)

    def test_overdue_detection(self):
        self.order.deadline = timezone.localdate() - timedelta(days=1)
        self.order.save()
        self.assertTrue(self.order.is_overdue)

    def test_completed_order_not_overdue(self):
        self.order.deadline = timezone.localdate() - timedelta(days=1)
        self.order.status = OrderStatus.COMPLETED
        self.order.save()
        self.assertFalse(self.order.is_overdue)
