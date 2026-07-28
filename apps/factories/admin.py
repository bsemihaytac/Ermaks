from django.contrib import admin

from .models import Factory


@admin.register(Factory)
class FactoryAdmin(admin.ModelAdmin):
    list_display = ("name", "code", "authorized_person", "phone", "is_active")
    list_filter = ("is_active",)
    search_fields = ("name", "code")
