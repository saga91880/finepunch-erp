from django.contrib import admin

from .models import CompanyProfile, Customer, Machine, Material, Process


@admin.register(CompanyProfile)
class CompanyProfileAdmin(admin.ModelAdmin):
    def has_add_permission(self, request):
        return not CompanyProfile.objects.exists()


@admin.register(Customer)
class CustomerAdmin(admin.ModelAdmin):
    list_display = ["name", "city", "state", "gstin", "phone"]
    search_fields = ["name", "gstin", "city"]


@admin.register(Material)
class MaterialAdmin(admin.ModelAdmin):
    list_display = ["__str__", "description", "rate_per_kg", "stock_kg", "reorder_level_kg"]
    list_filter = ["grade"]
    readonly_fields = ["stock_kg"]


@admin.register(Process)
class ProcessAdmin(admin.ModelAdmin):
    list_display = ["name", "stage", "rate", "unit", "sort"]
    list_editable = ["rate", "sort"]


@admin.register(Machine)
class MachineAdmin(admin.ModelAdmin):
    list_display = ["name", "stage", "details", "active"]
    list_filter = ["stage", "active"]
