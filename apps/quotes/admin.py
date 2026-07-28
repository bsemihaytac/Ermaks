from django.contrib import admin

from .models import Quote, QuoteLine


class QuoteLineInline(admin.TabularInline):
    model = QuoteLine
    extra = 0


@admin.register(Quote)
class QuoteAdmin(admin.ModelAdmin):
    list_display = ("number", "customer", "quote_date", "status", "prepared_by")
    list_filter = ("status", "quote_date")
    search_fields = ("number", "customer__name")
    inlines = [QuoteLineInline]
    date_hierarchy = "quote_date"
