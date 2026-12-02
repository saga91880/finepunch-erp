from django.contrib import admin

from .models import JobCard, JobEvent


class JobEventInline(admin.TabularInline):
    model = JobEvent
    extra = 0
    readonly_fields = ["stage", "action", "note", "user", "at"]


@admin.register(JobCard)
class JobCardAdmin(admin.ModelAdmin):
    list_display = ["number", "order_item", "step", "machine", "due_date", "qc_rejects"]
    search_fields = ["number", "order_item__description"]
    inlines = [JobEventInline]
