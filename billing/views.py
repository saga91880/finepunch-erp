from django import forms
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from sales.models import SalesOrder

from .models import Invoice
from .services import DispatchError, dispatch_and_invoice


class DispatchForm(forms.Form):
    invoice_date = forms.DateField(widget=forms.DateInput(attrs={"type": "date"}))
    dc_number = forms.CharField(label="Delivery challan no.", required=False, help_text="Leave blank to auto-number.")
    vehicle_number = forms.CharField(required=False)
    eway_bill = forms.CharField(label="E-way bill no.", required=False, help_text="Needed when the consignment exceeds ₹50,000.")


@login_required
def invoice_list(request):
    invoices = Invoice.objects.select_related("customer", "order")
    status = request.GET.get("status", "")
    today = timezone.localdate()
    if status == "unpaid":
        invoices = invoices.filter(paid_on__isnull=True)
    elif status == "overdue":
        invoices = invoices.filter(paid_on__isnull=True, due_date__lt=today)
    return render(request, "billing/invoice_list.html", {"invoices": invoices, "status": status})


@login_required
def invoice_detail(request, pk):
    inv = get_object_or_404(Invoice.objects.select_related("customer", "order"), pk=pk)
    return render(request, "billing/invoice_detail.html", {"inv": inv})


@login_required
def dispatch(request, order_pk):
    order = get_object_or_404(SalesOrder, pk=order_pk)
    form = DispatchForm(request.POST or None, initial={"invoice_date": timezone.localdate()})
    if request.method == "POST" and form.is_valid():
        try:
            inv = dispatch_and_invoice(order, form.cleaned_data["invoice_date"], form.cleaned_data["dc_number"],
                                       form.cleaned_data["vehicle_number"], form.cleaned_data["eway_bill"])
        except DispatchError as e:
            messages.error(request, str(e))
            return redirect(order)
        messages.success(request, f"Invoice {inv.number} created.")
        return redirect(inv)
    return render(request, "form_page.html", {"form": form, "title": f"Dispatch and invoice {order.number}",
                                              "intro": f"Taxable value ₹{order.total:,.2f}. GST is split by the customer's state ({order.customer.state}).",
                                              "back": "order_list"})


@login_required
@require_POST
def invoice_paid(request, pk):
    inv = get_object_or_404(Invoice, pk=pk)
    inv.paid_on = timezone.localdate()
    inv.payment_ref = request.POST.get("payment_ref", "")[:80]
    inv.save(update_fields=["paid_on", "payment_ref"])
    messages.success(request, f"{inv.number} marked paid.")
    return redirect(inv)
