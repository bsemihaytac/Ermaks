from django.contrib import admin

from .models import Warehouse


@admin.register(Warehouse)
class WarehouseAdmin(admin.ModelAdmin):
    list_display = ("name", "code", "factory", "warehouse_type", "is_active")
    list_filter = ("warehouse_type", "is_active", "factory")
    search_fields = ("name", "code")
