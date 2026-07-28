from django.contrib import admin

from .models import StockItem, StockMovement


@admin.register(StockItem)
class StockItemAdmin(admin.ModelAdmin):
    list_display = ("product", "warehouse", "quantity", "updated_at")
    list_filter = ("warehouse__factory", "warehouse")
    search_fields = ("product__code", "product__name")


@admin.register(StockMovement)
class StockMovementAdmin(admin.ModelAdmin):
    list_display = ("number", "movement_type", "product", "warehouse", "quantity", "created_at", "created_by")
    list_filter = ("movement_type", "factory", "warehouse")
    search_fields = ("number", "product__code", "product__name")
    date_hierarchy = "created_at"
    readonly_fields = ("created_at",)
