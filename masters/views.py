from decimal import Decimal

from django.contrib.auth.decorators import login_required
from django.db.models import F, Sum
from django.shortcuts import render
from django.utils import timezone

from billing.models import Invoice
from production.models import JobCard
from sales.models import Quote

from .models import STAGES, Material


@login_required
def dashboard(request):
    today = timezone.localdate()
    open_quotes = Quote.objects.filter(status__in=[Quote.DRAFT, Quote.SENT]).prefetch_related("lines__processes")
    live_jobs = list(JobCard.objects.filter(order_item__order__invoice__isnull=True)
                     .select_related("order_item__order__customer"))
    active = [j for j in live_jobs if not j.is_ready]
    late = [j for j in active if j.due_date < today]
    low = Material.objects.filter(stock_kg__lte=F("reorder_level_kg"))
    unpaid = Invoice.objects.filter(paid_on__isnull=True)
    overdue = unpaid.filter(due_date__lt=today).select_related("customer")
    month_sales = Invoice.objects.filter(date__year=today.year, date__month=today.month).aggregate(s=Sum("total"))["s"]
    counts = {code: 0 for code, _ in STAGES} | {"ready": 0}
    for j in live_jobs:
        counts[j.stage] += 1
    peak = max(counts.values()) or 1
    stages = [{"label": label, "n": counts[code], "pct": counts[code] * 100 // peak}
              for code, label in STAGES + [("ready", "Ready to dispatch")]]
    return render(request, "dashboard.html", {
        "open_quote_count": open_quotes.count(),
        "open_quote_value": sum((q.total for q in open_quotes), Decimal("0")),
        "active_count": len(active), "late": late, "low": low,
        "receivables": unpaid.aggregate(s=Sum("total"))["s"] or 0, "unpaid_count": unpaid.count(),
        "overdue": overdue, "month_sales": month_sales or 0, "stages": stages,
    })
