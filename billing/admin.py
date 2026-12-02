from django.contrib import admin

from .models import Invoice, InvoiceItem


class InvoiceItemInline(admin.TabularInline):
    model = InvoiceItem
    extra = 0


@admin.register(Invoice)
class InvoiceAdmin(admin.ModelAdmin):
    list_display = ["number", "customer", "date", "total", "paid_on"]
    search_fields = ["number", "customer__name", "dc_number"]
    inlines = [InvoiceItemInline]
