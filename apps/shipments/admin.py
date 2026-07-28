from django.contrib import admin

from .models import Shipment, ShipmentLine


class LineInline(admin.TabularInline):
    model = ShipmentLine
    extra = 0


@admin.register(Shipment)
class ShipmentAdmin(admin.ModelAdmin):
    list_display = ("number", "order", "customer", "status", "ship_date", "waybill_number")
    list_filter = ("status",)
    search_fields = ("number", "customer__name", "waybill_number")
    inlines = [LineInline]
