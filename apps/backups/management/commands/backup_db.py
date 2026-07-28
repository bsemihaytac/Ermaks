"""Otomatik yedekleme komutu (şartname 12).

Günlük otomatik yedek için zamanlanmış görevle çalıştırın:
  - Windows Görev Zamanlayıcı: her gün `python manage.py backup_db`
  - Linux cron:  0 2 * * *  cd /proje && python manage.py backup_db

Her çalıştırmada yeni bir yedek alır ve saklama süresini (varsayılan 15 gün) aşan
eski yedekleri siler.
"""
from django.core.management.base import BaseCommand

from backups import services


class Command(BaseCommand):
    help = "Otomatik veritabanı + medya yedeği alır ve eski yedekleri temizler."

    def add_arguments(self, parser):
        parser.add_argument("--retention", type=int, default=services.RETENTION_DAYS,
                            help="Saklama süresi (gün). Varsayılan: %(default)s")

    def handle(self, *args, **options):
        path = services.create_backup(kind="otomatik")
        self.stdout.write(self.style.SUCCESS(f"Yedek alındı: {path.name}"))
        removed = services.prune_backups(days=options["retention"])
        if removed:
            self.stdout.write(f"Silinen eski yedek: {len(removed)} adet")
        else:
            self.stdout.write("Silinecek eski yedek yok.")
