"""Eski Employee tabanli salesperson alanini kaldirir ve User tabanli
salesperson_user alanini 'salesperson' olarak yeniden adlandirir.

Veri, 0005_employees_to_users ile salesperson_user'a tasindigi icin
eski alan guvenle kaldirilabilir.
"""
from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ("quotes", "0005_employees_to_users"),
    ]

    operations = [
        migrations.RemoveField(model_name="quote", name="salesperson"),
        migrations.RenameField(
            model_name="quote", old_name="salesperson_user", new_name="salesperson"),
    ]
