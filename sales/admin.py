from django.contrib import admin

from .models import OrderItem, Quote, QuoteLine, SalesOrder


class QuoteLineInline(admin.TabularInline):
    model = QuoteLine
    extra = 0


@admin.register(Quote)
class QuoteAdmin(admin.ModelAdmin):
    list_display = ["number", "customer", "date", "status"]
    list_filter = ["status"]
    search_fields = ["number", "customer__name"]
    inlines = [QuoteLineInline]


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0


@admin.register(SalesOrder)
class SalesOrderAdmin(admin.ModelAdmin):
    list_display = ["number", "customer", "po_number", "order_date", "due_date", "released_at"]
    search_fields = ["number", "customer__name", "po_number"]
    inlines = [OrderItemInline]
