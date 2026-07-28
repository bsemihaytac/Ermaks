"""Calisanlari (Employee) kullaniciya (User) donusturur ve tekliflerin
'Teklif Veren' bilgisini yeni salesperson_user alanina tasir.

Giris ihtiyaci olmayan teklif-veren calisanlar kullanilamaz parola ile
olusturulur (giris yapamaz), is_salesperson=True olarak isaretlenir.
"""
from django.contrib.auth.hashers import make_password
from django.db import migrations

TR = str.maketrans("çğıöşüÇĞİÖŞÜ", "cgiosuCGIOSU")


def _slug_username(name, taken):
    base = (name or "personel").strip().translate(TR).lower()
    base = "".join(ch if ch.isalnum() else "." for ch in base)
    base = ".".join(p for p in base.split(".") if p) or "personel"
    username = base
    i = 1
    while username in taken:
        i += 1
        username = f"{base}{i}"
    taken.add(username)
    return username


def forwards(apps, schema_editor):
    Employee = apps.get_model("employees", "Employee")
    User = apps.get_model("accounts", "User")
    Quote = apps.get_model("quotes", "Quote")

    taken = set(User.objects.values_list("username", flat=True))
    unusable = make_password(None)  # giris yapilamaz
    mapping = {}

    for emp in Employee.objects.filter(is_deleted=False):
        parts = (emp.name or "").strip().split()
        first = parts[0] if parts else (emp.name or "Personel")
        last = " ".join(parts[1:]) if len(parts) > 1 else ""
        user = User.objects.create(
            username=_slug_username(emp.name, taken),
            first_name=first[:150],
            last_name=last[:150],
            email=emp.email or "",
            phone=emp.phone or "",
            title=emp.title or "",
            is_salesperson=True,
            is_active=bool(emp.is_active),
            is_staff=False,
            is_superuser=False,
            role="production_staff",
            password=unusable,
        )
        mapping[emp.pk] = user.pk

    for q in Quote.objects.filter(salesperson__isnull=False):
        uid = mapping.get(q.salesperson_id)
        if uid:
            q.salesperson_user_id = uid
            q.save(update_fields=["salesperson_user"])


class Migration(migrations.Migration):

    dependencies = [
        ("quotes", "0004_quote_salesperson_user"),
        ("accounts", "0004_user_is_salesperson_user_title"),
        ("employees", "0001_initial"),
    ]

    operations = [
        migrations.RunPython(forwards, migrations.RunPython.noop),
    ]
