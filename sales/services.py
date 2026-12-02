"""Workflow steps for quotes and orders."""
from datetime import timedelta
from decimal import Decimal

from django.db import transaction
from django.utils import timezone

from inventory.models import StockMovement
from masters.models import STAGE_ORDER, CompanyProfile, Material
from masters.numbering import next_number
from production.models import JobCard, JobEvent

from .models import OrderItem, Quote, SalesOrder


class WorkflowError(Exception):
    pass


@transaction.atomic
def convert_quote_to_order(quote: Quote, po_number="", due_days=14) -> SalesOrder:
    """Mark a quote won and create its sales order (once)."""
    if hasattr(quote, "order") and quote.order:
        return quote.order
    quote.status = Quote.WON
    quote.save(update_fields=["status"])
    today = timezone.localdate()
    order = SalesOrder.objects.create(
        number=next_number(SalesOrder, "SO-"), customer=quote.customer, quote=quote,
        po_number=po_number, order_date=today, due_date=today + timedelta(days=due_days))
    hsn = CompanyProfile.get().default_hsn
    for line in quote.lines.all():
        item = OrderItem.objects.create(
            order=order, description=line.description, drawing_no=line.drawing_no, hsn=hsn,
            quantity=line.quantity, rate=line.unit_price, grade=line.grade,
            thickness_mm=line.thickness_mm, blank_weight_kg=line.blank_weight_kg.quantize(Decimal("0.001")))
        item.processes.set(line.processes.all())
    return order


def route_for(item: OrderItem):
    stages = {p.stage for p in item.processes.all()}
    stages |= {"assembly", "qc"}
    return [s for s in STAGE_ORDER if s in stages]


@transaction.atomic
def release_order(order: SalesOrder, user=None):
    """Create one job card per item and issue sheet material from stock.

    Returns (jobs, warnings). Material that is not in the master list, or that
    goes below zero, produces a warning instead of blocking production.
    """
    if order.released_at:
        raise WorkflowError(f"{order.number} is already released to production.")
    jobs, warnings = [], []
    job_due = max(order.due_date - timedelta(days=1), timezone.localdate())
    for item in order.items.all():
        job = JobCard.objects.create(number=next_number(JobCard, "JC-"), order_item=item,
                                     route=route_for(item), due_date=job_due)
        JobEvent.objects.create(job=job, stage=job.stage, action=JobEvent.CREATE, user=user,
                                note=f"Released from {order.number}")
        jobs.append(job)
        need = (item.blank_weight_kg * item.quantity).quantize(Decimal("0.01"))
        material = Material.objects.filter(grade=item.grade, thickness_mm=item.thickness_mm).first()
        if not material:
            warnings.append(f"No stock item for {item.grade} {item.thickness_mm.normalize()} mm; issue material manually.")
        elif need > 0:
            StockMovement.record(material, StockMovement.ISSUE, -need, reference=job.number, job=job, user=user)
            if material.stock_kg < 0:
                warnings.append(f"{material} stock is now negative ({material.stock_kg} kg).")
    order.released_at = timezone.now()
    order.save(update_fields=["released_at"])
    return jobs, warnings
