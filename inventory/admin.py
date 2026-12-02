from django.contrib import admin

from .models import StockMovement


@admin.register(StockMovement)
class StockMovementAdmin(admin.ModelAdmin):
    """Read-only ledger: record movements from the Inventory screen so stock stays in step."""
    list_display = ["at", "material", "kind", "qty_kg", "reference", "user"]
    list_filter = ["kind", "material"]

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False
