"""Yedekleme testleri — geçici BACKUP_ROOT ile izole çalışır."""
import os
import tempfile
import zipfile
from pathlib import Path

from django.test import TestCase, override_settings

from customers.models import Customer
from . import services


class BackupServiceTests(TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.override = override_settings(BACKUP_ROOT=Path(self._tmp.name))
        self.override.enable()
        Customer.objects.create(name="Yedek Test Müşteri", code="Y1")

    def tearDown(self):
        self.override.disable()
        self._tmp.cleanup()

    def test_create_backup_contains_data_and_meta(self):
        path = services.create_backup(kind="manual")
        self.assertTrue(path.exists())
        with zipfile.ZipFile(path) as z:
            names = z.namelist()
            self.assertIn("data.json", names)
            self.assertIn("meta.txt", names)
            # Portatif yedek her zaman veriyi içermeli
            self.assertIn("Yedek Test Müşteri", z.read("data.json").decode("utf-8"))
            # (Not: test veritabanı bellek-içi olduğundan ham db.sqlite3
            #  yalnızca gerçek dosya-tabanlı ortamda yedeğe eklenir.)

    def test_list_backups(self):
        services.create_backup()
        items = services.list_backups()
        self.assertEqual(len(items), 1)
        self.assertTrue(items[0]["name"].startswith(services.PREFIX))
        self.assertGreater(items[0]["size"], 0)

    def test_prune_removes_old_only(self):
        p_old = services.create_backup()
        p_new = services.create_backup()
        # eski yedeğin zamanını 20 gün geriye al
        old_ts = (services.timezone.now().timestamp() - 20 * 86400)
        os.utime(p_old, (old_ts, old_ts))
        removed = services.prune_backups(days=15)
        self.assertIn(p_old.name, removed)
        self.assertTrue(p_new.exists())
        self.assertFalse(p_old.exists())

    def test_safe_path_rejects_traversal(self):
        for bad in ["../evil.zip", "ermaks-yedek-x/..\\y.zip", "notbackup.txt", "ermaks-yedek-x.exe"]:
            with self.assertRaises(ValueError):
                services._safe_path(bad)

    def test_human_size(self):
        self.assertEqual(services._human_size(512), "512 B")
        self.assertEqual(services._human_size(1536), "1.5 KB")


class BackupCommandTests(TestCase):
    def test_backup_db_command(self):
        with tempfile.TemporaryDirectory() as tmp:
            with override_settings(BACKUP_ROOT=Path(tmp)):
                from django.core.management import call_command
                call_command("backup_db", "--retention", "15")
                self.assertEqual(len(list(Path(tmp).glob("ermaks-yedek-*.zip"))), 1)
