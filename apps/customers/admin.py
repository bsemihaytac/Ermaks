from django.contrib import admin

from .models import Customer


@admin.register(Customer)
class CustomerAdmin(admin.ModelAdmin):
    list_display = ("name", "code", "contact_person", "phone", "is_active")
    list_filter = ("is_active",)
    search_fields = ("name", "code", "tax_number")
