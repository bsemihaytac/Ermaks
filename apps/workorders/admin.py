from django.contrib import admin

from .models import WorkOrder, WorkOrderMaterial


class MaterialInline(admin.TabularInline):
    model = WorkOrderMaterial
    extra = 0


@admin.register(WorkOrder)
class WorkOrderAdmin(admin.ModelAdmin):
    list_display = ("number", "product", "factory", "status", "planned_quantity", "produced_quantity")
    list_filter = ("status", "factory")
    search_fields = ("number", "product__name")
    inlines = [MaterialInline]
