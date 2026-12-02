"""Job cards that travel through the shop-floor route, with an audit trail for ISO 9001."""
from django.conf import settings
from django.db import models
from django.utils import timezone

from masters.models import STAGE_LABELS, STAGES, Machine


class JobCard(models.Model):
    number = models.CharField(max_length=30, unique=True, editable=False)
    order_item = models.ForeignKey("sales.OrderItem", on_delete=models.CASCADE, related_name="jobs")
    route = models.JSONField(help_text="Ordered list of stage codes")
    step = models.PositiveIntegerField(default=0)
    machine = models.ForeignKey(Machine, null=True, blank=True, on_delete=models.SET_NULL)
    due_date = models.DateField()
    qc_rejects = models.PositiveIntegerField(default=0)
    created = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["due_date", "number"]

    def __str__(self):
        return self.number

    @property
    def is_ready(self):
        return self.step >= len(self.route)

    @property
    def stage(self):
        return "ready" if self.is_ready else self.route[self.step]

    @property
    def stage_label(self):
        return "Ready" if self.is_ready else STAGE_LABELS[self.stage]

    @property
    def is_late(self):
        return not self.is_ready and self.due_date < timezone.localdate()

    def route_steps(self):
        return [{"label": STAGE_LABELS[s], "state": "done" if i < self.step else "current" if i == self.step else ""}
                for i, s in enumerate(self.route)]


class JobEvent(models.Model):
    ADVANCE, BACK, REJECT, ASSIGN, CREATE = "advance", "back", "reject", "assign", "create"
    ACTIONS = [(CREATE, "Created"), (ADVANCE, "Completed stage"), (BACK, "Moved back"),
               (REJECT, "QC reject"), (ASSIGN, "Machine assigned")]
    job = models.ForeignKey(JobCard, on_delete=models.CASCADE, related_name="events")
    stage = models.CharField(max_length=20, choices=STAGES + [("ready", "Ready")])
    action = models.CharField(max_length=10, choices=ACTIONS)
    note = models.CharField(max_length=200, blank=True)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL)
    at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-at"]
