"""Rol tabanli menu/erisim yetki testleri."""
from django.test import TestCase
from django.urls import reverse

from .models import Role, RolePermission, User
from . import permissions as perm


class RolePermissionLogicTests(TestCase):
    def test_manager_sees_everything(self):
        u = User.objects.create_user("mgr", password="x", role=Role.MANAGER)
        for s in perm.SECTIONS:
            self.assertTrue(perm.user_can_view(u, s["key"]))
        self.assertTrue(perm.user_can_export(u))

    def test_default_production_staff_limited(self):
        u = User.objects.create_user("prod", password="x", role=Role.PRODUCTION_STAFF)
        # varsayilan: makine/is emri/malzeme talebi acik; siparis kapali
        self.assertTrue(perm.user_can_view(u, "machines"))
        self.assertFalse(perm.user_can_view(u, "orders"))
        self.assertTrue(perm.user_can_view(u, "dashboard"))  # her zaman
        self.assertFalse(perm.user_can_export(u))  # varsayilan kapali

    def test_configured_permission_overrides_default(self):
        RolePermission.objects.create(
            role=Role.PRODUCTION_STAFF, sections=["orders"], can_export=True)
        u = User.objects.create_user("prod2", password="x", role=Role.PRODUCTION_STAFF)
        self.assertTrue(perm.user_can_view(u, "orders"))
        self.assertFalse(perm.user_can_view(u, "machines"))  # artik listede yok
        self.assertTrue(perm.user_can_export(u))


class SectionAccessMiddlewareTests(TestCase):
    def setUp(self):
        self.prod = User.objects.create_user("prod", password="x", role=Role.PRODUCTION_STAFF)
        self.mgr = User.objects.create_user("mgr", password="x", role=Role.MANAGER)

    def test_blocked_section_redirects(self):
        self.client.force_login(self.prod)
        # uretim personeli varsayilan olarak siparisleri goremez -> dashboard'a yonlenir
        resp = self.client.get(reverse("orders:list"))
        self.assertEqual(resp.status_code, 302)
        self.assertIn(reverse("core:dashboard"), resp.url)

    def test_allowed_section_ok(self):
        self.client.force_login(self.prod)
        resp = self.client.get(reverse("machines:list"))
        self.assertEqual(resp.status_code, 200)

    def test_manager_not_blocked(self):
        self.client.force_login(self.mgr)
        resp = self.client.get(reverse("orders:list"))
        self.assertEqual(resp.status_code, 200)

    def test_export_blocked_without_permission(self):
        # uretim personeline siparis erisimi ver ama export'u kapali birak
        RolePermission.objects.create(
            role=Role.PRODUCTION_STAFF, sections=["orders"], can_export=False)
        self.client.force_login(self.prod)
        resp = self.client.get(reverse("orders:export_list"))
        self.assertEqual(resp.status_code, 302)  # export engellendi

    def test_export_allowed_with_permission(self):
        RolePermission.objects.create(
            role=Role.PRODUCTION_STAFF, sections=["orders"], can_export=True)
        self.client.force_login(self.prod)
        resp = self.client.get(reverse("orders:export_list"))
        self.assertEqual(resp.status_code, 200)


class RolePermissionAdminViewTests(TestCase):
    def test_only_manager_can_open(self):
        prod = User.objects.create_user("prod", password="x", role=Role.PRODUCTION_STAFF)
        self.client.force_login(prod)
        # rol yetkileri sayfasi accounts ad alaninda; middleware bunu engellemez ama
        # manager_required engeller -> 403
        resp = self.client.get(reverse("accounts:role_permissions"))
        self.assertEqual(resp.status_code, 403)

    def test_manager_can_save_matrix(self):
        mgr = User.objects.create_user("mgr", password="x", role=Role.MANAGER)
        self.client.force_login(mgr)
        resp = self.client.post(reverse("accounts:role_permissions"), {
            "sec__warehouse_staff__inventory": "on",
            "sec__warehouse_staff__shipments": "on",
            "export__warehouse_staff": "on",
        })
        self.assertEqual(resp.status_code, 302)
        rp = RolePermission.objects.get(role=Role.WAREHOUSE_STAFF)
        self.assertIn("inventory", rp.sections)
        self.assertIn("shipments", rp.sections)
        self.assertNotIn("orders", rp.sections)
        self.assertTrue(rp.can_export)
