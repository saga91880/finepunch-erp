"""Enquiries/quotes with sheet-metal costing, and sales orders."""
from decimal import ROUND_HALF_UP, Decimal

from django.db import models
from django.urls import reverse

from masters.models import DENSITY, GRADES, Customer, Material, Process

TWO = Decimal("0.01")


def money(x):
    return Decimal(x).quantize(TWO, rounding=ROUND_HALF_UP)


class Quote(models.Model):
    DRAFT, SENT, WON, LOST = "draft", "sent", "won", "lost"
    STATUSES = [(DRAFT, "Draft"), (SENT, "Sent"), (WON, "Won"), (LOST, "Lost")]
    number = models.CharField(max_length=30, unique=True, editable=False)
    customer = models.ForeignKey(Customer, on_delete=models.PROTECT, related_name="quotes")
    enquiry_ref = models.CharField("Customer enquiry ref", max_length=80, blank=True)
    date = models.DateField()
    valid_until = models.DateField()
    status = models.CharField(max_length=10, choices=STATUSES, default=DRAFT)
    notes = models.TextField(blank=True)
    created = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-number"]

    def __str__(self):
        return self.number

    def get_absolute_url(self):
        return reverse("quote_edit", args=[self.pk])

    @property
    def total(self):
        return sum((line.line_total for line in self.lines.all()), Decimal("0"))


class QuoteLine(models.Model):
    """One part. Cost = blank weight x material rate + process charges, then margin."""
    quote = models.ForeignKey(Quote, on_delete=models.CASCADE, related_name="lines")
    description = models.CharField(max_length=200)
    drawing_no = models.CharField(max_length=60, blank=True)
    grade = models.CharField(max_length=2, choices=GRADES, default="MS")
    thickness_mm = models.DecimalField(max_digits=5, decimal_places=2, default=Decimal("2"))
    length_mm = models.DecimalField("Blank length (mm)", max_digits=8, decimal_places=1)
    width_mm = models.DecimalField("Blank width (mm)", max_digits=8, decimal_places=1)
    quantity = models.PositiveIntegerField(default=1)
    bends = models.PositiveIntegerField("Bends per piece", default=0)
    processes = models.ManyToManyField(Process, blank=True)
    margin_pct = models.DecimalField("Margin %", max_digits=5, decimal_places=2, default=Decimal("20"))

    def __str__(self):
        return self.description

    @property
    def blank_weight_kg(self):
        return self.length_mm * self.width_mm * self.thickness_mm * DENSITY[self.grade] / Decimal(1_000_000)

    @property
    def material_cost(self):
        return self.blank_weight_kg * Material.rate_for(self.grade, self.thickness_mm)

    def process_cost_for(self, processes):
        area_m2 = self.length_mm * self.width_mm / Decimal(1_000_000) * 2
        total = Decimal("0")
        for p in processes:
            qty = {Process.PER_BEND: Decimal(self.bends), Process.PER_SQM: area_m2,
                   Process.PER_KG: self.blank_weight_kg}.get(p.unit, Decimal(1))
            total += p.rate * qty
        return total

    @property
    def process_cost(self):
        return self.process_cost_for(self.processes.all()) if self.pk else Decimal("0")

    @property
    def unit_price(self):
        return money((self.material_cost + self.process_cost) * (1 + self.margin_pct / 100))

    @property
    def line_total(self):
        return self.unit_price * self.quantity


class SalesOrder(models.Model):
    number = models.CharField(max_length=30, unique=True, editable=False)
    customer = models.ForeignKey(Customer, on_delete=models.PROTECT, related_name="orders")
    quote = models.OneToOneField(Quote, null=True, blank=True, on_delete=models.SET_NULL, related_name="order")
    po_number = models.CharField("Customer PO no.", max_length=80, blank=True)
    order_date = models.DateField()
    due_date = models.DateField("Delivery due")
    released_at = models.DateTimeField(null=True, blank=True, editable=False)
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ["-number"]

    def __str__(self):
        return self.number

    def get_absolute_url(self):
        return reverse("order_detail", args=[self.pk])

    @property
    def total(self):
        return sum((i.amount for i in self.items.all()), Decimal("0"))

    @property
    def status(self):
        if hasattr(self, "invoice"):
            return "Dispatched"
        if not self.released_at:
            return "Open"
        jobs = [j for i in self.items.all() for j in i.jobs.all()]
        if jobs and all(j.is_ready for j in jobs):
            return "Ready to dispatch"
        return "In production"


class OrderItem(models.Model):
    order = models.ForeignKey(SalesOrder, on_delete=models.CASCADE, related_name="items")
    description = models.CharField(max_length=200)
    drawing_no = models.CharField(max_length=60, blank=True)
    hsn = models.CharField("HSN", max_length=10, blank=True)
    quantity = models.PositiveIntegerField()
    rate = models.DecimalField(max_digits=12, decimal_places=2)
    grade = models.CharField(max_length=2, choices=GRADES, default="MS")
    thickness_mm = models.DecimalField(max_digits=5, decimal_places=2, default=Decimal("2"))
    blank_weight_kg = models.DecimalField(max_digits=10, decimal_places=3, default=0)
    processes = models.ManyToManyField(Process, blank=True)

    def __str__(self):
        return self.description

    @property
    def amount(self):
        return money(self.rate * self.quantity)
