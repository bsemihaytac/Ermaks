from django.contrib import admin

from .models import MaterialRequest, MaterialRequestLine


class LineInline(admin.TabularInline):
    model = MaterialRequestLine
    extra = 0


@admin.register(MaterialRequest)
class MaterialRequestAdmin(admin.ModelAdmin):
    list_display = ("number", "factory", "warehouse", "status", "request_date", "requester")
    list_filter = ("status", "factory")
    search_fields = ("number",)
    inlines = [LineInline]
