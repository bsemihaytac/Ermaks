"""Makine testleri."""
from django.test import TestCase

from accounts.models import Role, User
from factories.models import Factory
from .models import Machine, MachineStatus, MaintenanceRecord


class MachineTests(TestCase):
    def setUp(self):
        self.f1 = Factory.objects.create(name="F1", code="F1")
        self.f2 = Factory.objects.create(name="F2", code="F2")
        self.m = Machine.objects.create(name="CNC", code="MAK-1", factory=self.f1,
                                        status=MachineStatus.RUNNING)

    def test_status_css(self):
        self.assertEqual(self.m.status_css, "status-green")

    def test_open_maintenance_count(self):
        MaintenanceRecord.objects.create(machine=self.m, description="arıza", is_done=False)
        MaintenanceRecord.objects.create(machine=self.m, description="bakım", is_done=True)
        self.assertEqual(self.m.open_maintenance_count, 1)

    def test_factory_scope(self):
        u = User.objects.create_user("op", password="x", role=Role.WAREHOUSE_STAFF)
        u.factories.set([self.f1])
        accessible = Machine.objects.filter(factory__in=u.accessible_factories())
        self.assertIn(self.m, accessible)
        m2 = Machine.objects.create(name="X", code="MAK-2", factory=self.f2)
        self.assertNotIn(m2, accessible)
