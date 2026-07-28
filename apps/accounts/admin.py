from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import User


@admin.register(User)
class CustomUserAdmin(UserAdmin):
    list_display = ("username", "first_name", "last_name", "role", "is_active")
    list_filter = ("role", "is_active", "factories")
    filter_horizontal = ("factories", "groups", "user_permissions")
    fieldsets = UserAdmin.fieldsets + (
        ("ERP Bilgileri", {"fields": ("role", "phone", "factories")}),
    )
