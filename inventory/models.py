"""Stock ledger for sheet material. Material.stock_kg is kept in step with it."""
from django.conf import settings
from django.db import models, transaction
from django.db.models import F

from masters.models import Material


class StockMovement(models.Model):
    RECEIPT, ISSUE, ADJUST = "receipt", "issue", "adjust"
    KINDS = [(RECEIPT, "Receipt"), (ISSUE, "Issue"), (ADJUST, "Adjustment")]
    material = models.ForeignKey(Material, on_delete=models.PROTECT, related_name="movements")
    kind = models.CharField(max_length=10, choices=KINDS)
    qty_kg = models.DecimalField(max_digits=12, decimal_places=2, help_text="Positive in, negative out")
    reference = models.CharField(max_length=120, blank=True, help_text="GRN, supplier invoice, job card…")
    job = models.ForeignKey("production.JobCard", null=True, blank=True, on_delete=models.SET_NULL)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL)
    at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-at"]

    def __str__(self):
        return f"{self.get_kind_display()} {self.qty_kg} kg {self.material}"

    @classmethod
    def record(cls, material, kind, qty_kg, reference="", job=None, user=None):
        with transaction.atomic():
            mv = cls.objects.create(material=material, kind=kind, qty_kg=qty_kg, reference=reference, job=job, user=user)
            Material.objects.filter(pk=material.pk).update(stock_kg=F("stock_kg") + qty_kg)
        material.refresh_from_db(fields=["stock_kg"])
        return mv
