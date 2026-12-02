"""Master data: company profile, customers, materials, processes and machines."""
from decimal import Decimal

from django.db import models

STAGES = [
    ("cutting", "Cutting"),
    ("punching", "Punching"),
    ("bending", "Bending"),
    ("welding", "Welding"),
    ("finishing", "Surface finish"),
    ("assembly", "Assembly & packing"),
    ("qc", "QC"),
]
STAGE_ORDER = [s for s, _ in STAGES]
STAGE_LABELS = dict(STAGES)

GRADES = [
    ("MS", "Mild steel (CRCA/HR)"),
    ("GI", "Galvanized iron"),
    ("SS", "Stainless steel"),
    ("AL", "Aluminium"),
    ("CU", "Copper"),
]
# Density in g/cm3, used for blank weight = L x W x T x density.
DENSITY = {"MS": Decimal("7.85"), "GI": Decimal("7.85"), "SS": Decimal("8.00"),
           "AL": Decimal("2.70"), "CU": Decimal("8.96")}
DEFAULT_RATE = {"MS": Decimal("68"), "GI": Decimal("78"), "SS": Decimal("230"),
                "AL": Decimal("260"), "CU": Decimal("820")}


class CompanyProfile(models.Model):
    """Single row holding the seller details printed on quotes and invoices."""
    name = models.CharField(max_length=200, default="Fine Punch Fab Pvt. Ltd.")
    address = models.TextField(default="No 16/3, Doddanamangala Road, Electronic City Phase 2, Bengaluru 560100")
    state = models.CharField(max_length=60, default="Karnataka")
    gstin = models.CharField("GSTIN", max_length=15, blank=True)
    phone = models.CharField(max_length=60, blank=True)
    email = models.EmailField(blank=True)
    bank_details = models.TextField(blank=True)
    default_hsn = models.CharField("Default HSN", max_length=10, default="7326")
    gst_rate = models.DecimalField("GST %", max_digits=5, decimal_places=2, default=Decimal("18"))

    class Meta:
        verbose_name = "company profile"

    def __str__(self):
        return self.name

    @classmethod
    def get(cls):
        obj, _ = cls.objects.get_or_create(pk=1)
        return obj


class Customer(models.Model):
    name = models.CharField(max_length=200, unique=True)
    contact_person = models.CharField(max_length=120, blank=True)
    phone = models.CharField(max_length=40, blank=True)
    email = models.EmailField(blank=True)
    gstin = models.CharField("GSTIN", max_length=15, blank=True)
    address = models.TextField(blank=True)
    city = models.CharField(max_length=80, blank=True)
    state = models.CharField(max_length=60, default="Karnataka")
    payment_terms_days = models.PositiveIntegerField(default=30)
    created = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class Material(models.Model):
    grade = models.CharField(max_length=2, choices=GRADES)
    thickness_mm = models.DecimalField(max_digits=5, decimal_places=2)
    description = models.CharField(max_length=120, blank=True)
    sheet_size = models.CharField(max_length=40, default="2500 x 1250")
    rate_per_kg = models.DecimalField(max_digits=10, decimal_places=2)
    reorder_level_kg = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    stock_kg = models.DecimalField(max_digits=12, decimal_places=2, default=0, editable=False)

    class Meta:
        ordering = ["grade", "thickness_mm"]
        unique_together = [("grade", "thickness_mm")]

    def __str__(self):
        return f"{self.grade} {self.thickness_mm.normalize()} mm"

    @property
    def needs_reorder(self):
        return self.stock_kg <= self.reorder_level_kg

    @classmethod
    def rate_for(cls, grade, thickness):
        m = cls.objects.filter(grade=grade, thickness_mm=thickness).first()
        return m.rate_per_kg if m else DEFAULT_RATE.get(grade, Decimal("70"))


class Process(models.Model):
    PER_PIECE, PER_BEND, PER_SQM, PER_KG = "piece", "bend", "sqm", "kg"
    UNITS = [(PER_PIECE, "per piece"), (PER_BEND, "per bend"), (PER_SQM, "per m² (both sides)"), (PER_KG, "per kg")]
    name = models.CharField(max_length=60, unique=True)
    stage = models.CharField(max_length=20, choices=STAGES)
    rate = models.DecimalField(max_digits=10, decimal_places=2)
    unit = models.CharField(max_length=10, choices=UNITS, default=PER_PIECE)
    sort = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["sort", "name"]
        verbose_name_plural = "processes"

    def __str__(self):
        return self.name


class Machine(models.Model):
    name = models.CharField(max_length=80, unique=True)
    stage = models.CharField(max_length=20, choices=STAGES)
    details = models.CharField(max_length=200, blank=True)
    active = models.BooleanField(default=True)

    class Meta:
        ordering = ["stage", "name"]

    def __str__(self):
        return self.name
