import json
from datetime import timedelta

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from masters.models import DEFAULT_RATE, DENSITY, Customer, Material, Process
from masters.numbering import next_number

from .forms import CustomerForm, OrderItemFormSet, QuoteForm, QuoteLineFormSet, SalesOrderForm
from .models import Quote, SalesOrder
from .services import WorkflowError, convert_quote_to_order, release_order


def costing_context():
    """Rates the quote page's live calculator needs (mirrors QuoteLine maths)."""
    return json.dumps({
        "density": {k: float(v) for k, v in DENSITY.items()},
        "defaultRate": {k: float(v) for k, v in DEFAULT_RATE.items()},
        "materials": [{"g": m.grade, "t": float(m.thickness_mm), "r": float(m.rate_per_kg)} for m in Material.objects.all()],
        "processes": {str(p.pk): {"rate": float(p.rate), "unit": p.unit} for p in Process.objects.all()},
    })


@login_required
def quote_list(request):
    qs = Quote.objects.select_related("customer").prefetch_related("lines__processes")
    status, q = request.GET.get("status", ""), request.GET.get("q", "")
    if status:
        qs = qs.filter(status=status)
    if q:
        qs = qs.filter(Q(number__icontains=q) | Q(customer__name__icontains=q) | Q(lines__description__icontains=q)).distinct()
    return render(request, "sales/quote_list.html", {"quotes": qs, "status": status, "q": q, "statuses": Quote.STATUSES})


@login_required
def quote_edit(request, pk=None):
    quote = get_object_or_404(Quote, pk=pk) if pk else None
    if request.method == "POST":
        form = QuoteForm(request.POST, instance=quote)
        formset = QuoteLineFormSet(request.POST, instance=quote or Quote())
        if form.is_valid() and formset.is_valid():
            with transaction.atomic():
                obj = form.save(commit=False)
                if not obj.number:
                    obj.number = next_number(Quote, "QT-")
                obj.save()
                formset.instance = obj
                formset.save()
            messages.success(request, f"Quote {obj.number} saved.")
            return redirect("quote_edit", pk=obj.pk)
    else:
        today = timezone.localdate()
        form = QuoteForm(instance=quote, initial=None if quote else {
            "date": today, "valid_until": today + timedelta(days=15), "customer": request.GET.get("customer")})
        formset = QuoteLineFormSet(instance=quote or Quote())
    return render(request, "sales/quote_form.html", {"quote": quote, "form": form, "formset": formset,
                                                     "costing": costing_context()})


@login_required
@require_POST
def quote_win(request, pk):
    quote = get_object_or_404(Quote, pk=pk)
    order = convert_quote_to_order(quote, po_number=request.POST.get("po_number", ""))
    messages.success(request, f"Quote {quote.number} won. Sales order {order.number} created; add the customer PO and due date.")
    return redirect("order_edit", pk=order.pk)


@login_required
@require_POST
def quote_lose(request, pk):
    quote = get_object_or_404(Quote, pk=pk)
    quote.status = Quote.LOST
    quote.save(update_fields=["status"])
    messages.info(request, f"Quote {quote.number} marked lost.")
    return redirect("quote_list")


@login_required
def order_list(request):
    orders = SalesOrder.objects.select_related("customer", "invoice").prefetch_related("items__jobs")
    q = request.GET.get("q", "")
    if q:
        orders = orders.filter(Q(number__icontains=q) | Q(customer__name__icontains=q) | Q(po_number__icontains=q))
    return render(request, "sales/order_list.html", {"orders": orders, "q": q, "today": timezone.localdate()})


@login_required
def order_edit(request, pk=None):
    order = get_object_or_404(SalesOrder, pk=pk) if pk else None
    if order and order.released_at:
        messages.warning(request, "This order is already in production; its items can't be edited.")
        return redirect(order)
    if request.method == "POST":
        form = SalesOrderForm(request.POST, instance=order)
        formset = OrderItemFormSet(request.POST, instance=order or SalesOrder())
        if form.is_valid() and formset.is_valid():
            with transaction.atomic():
                obj = form.save(commit=False)
                if not obj.number:
                    obj.number = next_number(SalesOrder, "SO-")
                obj.save()
                formset.instance = obj
                formset.save()
            messages.success(request, f"Order {obj.number} saved.")
            return redirect(obj)
    else:
        today = timezone.localdate()
        form = SalesOrderForm(instance=order, initial=None if order else {"order_date": today, "due_date": today + timedelta(days=14)})
        formset = OrderItemFormSet(instance=order or SalesOrder())
    return render(request, "sales/order_form.html", {"order": order, "form": form, "formset": formset})


@login_required
def order_detail(request, pk):
    order = get_object_or_404(SalesOrder.objects.select_related("customer"), pk=pk)
    return render(request, "sales/order_detail.html", {"order": order})


@login_required
@require_POST
def order_release(request, pk):
    order = get_object_or_404(SalesOrder, pk=pk)
    try:
        jobs, warnings = release_order(order, user=request.user)
    except WorkflowError as e:
        messages.error(request, str(e))
        return redirect(order)
    messages.success(request, f"{len(jobs)} job card(s) created for {order.number}.")
    for w in warnings:
        messages.warning(request, w)
    return redirect(order)


@login_required
def customer_list(request):
    q = request.GET.get("q", "")
    customers = Customer.objects.all()
    if q:
        customers = customers.filter(Q(name__icontains=q) | Q(city__icontains=q) | Q(gstin__icontains=q))
    return render(request, "sales/customer_list.html", {"customers": customers, "q": q})


@login_required
def customer_edit(request, pk=None):
    customer = get_object_or_404(Customer, pk=pk) if pk else None
    form = CustomerForm(request.POST or None, instance=customer)
    if request.method == "POST" and form.is_valid():
        c = form.save()
        messages.success(request, f"{c.name} saved.")
        return redirect("customer_list")
    return render(request, "form_page.html", {"form": form, "title": f"Edit {customer}" if customer else "Add customer",
                                              "back": "customer_list"})
