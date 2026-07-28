from django.contrib import admin

from .models import Order, OrderLine


class OrderLineInline(admin.TabularInline):
    model = OrderLine
    extra = 0


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ("number", "customer", "order_date", "deadline", "status")
    list_filter = ("status", "order_date")
    search_fields = ("number", "customer__name")
    inlines = [OrderLineInline]
    date_hierarchy = "order_date"
