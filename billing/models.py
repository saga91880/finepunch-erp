"""GST tax invoices with delivery challan details."""
from datetime import date

from django.db import models
from django.urls import reverse
from django.utils import timezone

from masters.models import Customer


def financial_year(d: date) -> str:
    """Indian financial year label, e.g. 2026-12-02 -> '26-27'."""
    start = d.year if d.month >= 4 else d.year - 1
    return f"{start % 100:02d}-{(start + 1) % 100:02d}"


class Invoice(models.Model):
    number = models.CharField(max_length=30, unique=True, editable=False)
    order = models.OneToOneField("sales.SalesOrder", on_delete=models.PROTECT, related_name="invoice")
    customer = models.ForeignKey(Customer, on_delete=models.PROTECT, related_name="invoices")
    date = models.DateField()
    due_date = models.DateField()
    dc_number = models.CharField("Delivery challan no.", max_length=40)
    vehicle_number = models.CharField(max_length=20, blank=True)
    eway_bill = models.CharField("E-way bill no.", max_length=20, blank=True)
    place_of_supply = models.CharField(max_length=60)
    taxable = models.DecimalField(max_digits=14, decimal_places=2)
    cgst = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    sgst = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    igst = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    round_off = models.DecimalField(max_digits=6, decimal_places=2, default=0)
    total = models.DecimalField(max_digits=14, decimal_places=2)
    paid_on = models.DateField(null=True, blank=True)
    payment_ref = models.CharField(max_length=80, blank=True)

    class Meta:
        ordering = ["-date", "-number"]

    def __str__(self):
        return self.number

    def get_absolute_url(self):
        return reverse("invoice_detail", args=[self.pk])

    @property
    def status(self):
        if self.paid_on:
            return "Paid"
        return "Overdue" if self.due_date < timezone.localdate() else "Unpaid"

    @property
    def is_interstate(self):
        return self.igst > 0


class InvoiceItem(models.Model):
    invoice = models.ForeignKey(Invoice, on_delete=models.CASCADE, related_name="items")
    description = models.CharField(max_length=200)
    hsn = models.CharField("HSN", max_length=10)
    quantity = models.PositiveIntegerField()
    rate = models.DecimalField(max_digits=12, decimal_places=2)
    amount = models.DecimalField(max_digits=14, decimal_places=2)
