from django.contrib import admin

from .models import Machine, MaintenanceRecord


class MaintenanceInline(admin.TabularInline):
    model = MaintenanceRecord
    extra = 0


@admin.register(Machine)
class MachineAdmin(admin.ModelAdmin):
    list_display = ("name", "code", "factory", "machine_type", "status")
    list_filter = ("status", "machine_type", "factory")
    search_fields = ("name", "code", "serial_number")
    inlines = [MaintenanceInline]


@admin.register(MaintenanceRecord)
class MaintenanceRecordAdmin(admin.ModelAdmin):
    list_display = ("machine", "record_type", "date", "is_done", "performed_by")
    list_filter = ("record_type", "is_done")
    search_fields = ("machine__name", "description")
