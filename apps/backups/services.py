"""Yedekleme iş mantığı (şartname 12): elle/otomatik yedek, 15 gün saklama, geri yükleme.

Yedek = tek bir .zip:
  - data.json  : dumpdata (veritabanı bağımsız, taşınabilir)
  - db.sqlite3 : (SQLite ise) tam sadakatli ham kopya
  - media/...  : yüklenen dosyalar
  - meta.txt   : yedek üst bilgisi
"""
import io
import os
import shutil
import tempfile
import zipfile
from datetime import datetime
from pathlib import Path

from django.conf import settings
from django.core.management import call_command
from django.utils import timezone

PREFIX = "ermaks-yedek-"
EXT = ".zip"
RETENTION_DAYS = getattr(settings, "BACKUP_RETENTION_DAYS", 15)

# dumpdata dışında bırakılacak (yeniden yüklemede çakışan/gereksiz) tablolar
_EXCLUDE = ["contenttypes", "auth.permission", "sessions.session", "admin.logentry"]


def _root():
    p = Path(settings.BACKUP_ROOT)
    p.mkdir(parents=True, exist_ok=True)
    return p


def _is_sqlite():
    return "sqlite3" in settings.DATABASES["default"]["ENGINE"]


def _dumpdata_json():
    buf = io.StringIO()
    args = []
    for e in _EXCLUDE:
        args += ["--exclude", e]
    call_command("dumpdata", *args, "--natural-foreign", "--natural-primary",
                 indent=2, stdout=buf)
    return buf.getvalue()


def create_backup(kind="manual"):
    """Yeni bir yedek .zip oluşturur ve yolunu döndürür."""
    root = _root()
    ts = timezone.localtime().strftime("%Y%m%d-%H%M%S")
    path = root / f"{PREFIX}{ts}{EXT}"
    # aynı saniyede ikinci yedek: sonuna sayı ekle
    n = 1
    while path.exists():
        path = root / f"{PREFIX}{ts}-{n}{EXT}"
        n += 1

    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("data.json", _dumpdata_json())
        z.writestr("meta.txt",
                   f"kind={kind}\n"
                   f"created={timezone.localtime().isoformat()}\n"
                   f"engine={settings.DATABASES['default']['ENGINE']}\n")
        if _is_sqlite():
            dbfile = Path(settings.DATABASES["default"]["NAME"])
            if dbfile.exists():
                z.write(dbfile, "db.sqlite3")
        media = Path(settings.MEDIA_ROOT)
        if media.exists():
            for f in media.rglob("*"):
                if f.is_file():
                    z.write(f, f"media/{f.relative_to(media).as_posix()}")
    return path


def list_backups():
    """Yedekleri (yeni→eski) meta bilgileriyle döndürür."""
    tz = timezone.get_current_timezone()
    items = []
    for p in _root().glob(f"{PREFIX}*{EXT}"):
        st = p.stat()
        items.append({
            "name": p.name,
            "size": st.st_size,
            "size_h": _human_size(st.st_size),
            "created": datetime.fromtimestamp(st.st_mtime, tz=tz),
        })
    items.sort(key=lambda x: x["created"], reverse=True)
    return items


def _human_size(n):
    size = float(n)
    for unit in ("B", "KB", "MB", "GB"):
        if size < 1024 or unit == "GB":
            return f"{size:.0f} {unit}" if unit == "B" else f"{size:.1f} {unit}"
        size /= 1024
    return f"{size:.1f} GB"


def prune_backups(days=RETENTION_DAYS):
    """`days` günden eski yedekleri siler; silinenlerin adını döndürür."""
    cutoff = timezone.now().timestamp() - days * 86400
    removed = []
    for p in _root().glob(f"{PREFIX}*{EXT}"):
        if p.stat().st_mtime < cutoff:
            p.unlink()
            removed.append(p.name)
    return removed


def _safe_path(name):
    """Yol geçişini (path traversal) engelle; sadece kendi yedek dosyalarımıza izin ver."""
    if ("/" in name or "\\" in name or ".." in name
            or not name.startswith(PREFIX) or not name.endswith(EXT)):
        raise ValueError("Geçersiz yedek adı.")
    return _root() / name


def backup_path(name):
    p = _safe_path(name)
    if not p.exists():
        raise FileNotFoundError(name)
    return p


def delete_backup(name):
    backup_path(name).unlink()


def restore_backup(name):
    """Yedeği geri yükler.

    SQLite ise ham db dosyasını geri yazar (önce güvenlik yedeği alınır).
    Diğer veritabanlarında `flush` + `loaddata data.json` uygulanır.
    Her durumda media dosyaları da geri yüklenir.
    """
    from django.db import connections

    p = backup_path(name)
    # Geri yüklemeden önce mevcut durumun güvenlik yedeği
    safety = create_backup(kind="restore-oncesi-guvenlik")

    with zipfile.ZipFile(p) as z:
        names = set(z.namelist())
        if _is_sqlite() and "db.sqlite3" in names:
            dbfile = Path(settings.DATABASES["default"]["NAME"])
            connections.close_all()
            with z.open("db.sqlite3") as src, open(dbfile, "wb") as dst:
                shutil.copyfileobj(src, dst)
        elif "data.json" in names:
            with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False,
                                             encoding="utf-8") as tf:
                tf.write(z.read("data.json").decode("utf-8"))
                tmp = tf.name
            try:
                call_command("flush", "--noinput")
                call_command("loaddata", tmp)
            finally:
                os.unlink(tmp)

        media = Path(settings.MEDIA_ROOT)
        for nm in names:
            if nm.startswith("media/") and nm != "media/":
                target = media / nm[len("media/"):]
                target.parent.mkdir(parents=True, exist_ok=True)
                with z.open(nm) as src, open(target, "wb") as dst:
                    shutil.copyfileobj(src, dst)
    return safety
