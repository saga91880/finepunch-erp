from datetime import timedelta
from decimal import ROUND_HALF_UP, Decimal

from django.db import transaction

from masters.models import CompanyProfile
from masters.numbering import next_number

from .models import Invoice, InvoiceItem, financial_year


class DispatchError(Exception):
    pass


def gst_split(taxable: Decimal, seller_state: str, buyer_state: str, rate: Decimal):
    """Intra-state supply: CGST + SGST at half rate each. Inter-state: IGST."""
    q = lambda x: x.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)  # noqa: E731
    if seller_state.strip().lower() == (buyer_state or seller_state).strip().lower():
        half = q(taxable * rate / 200)
        return {"cgst": half, "sgst": half, "igst": Decimal("0")}
    return {"cgst": Decimal("0"), "sgst": Decimal("0"), "igst": q(taxable * rate / 100)}


@transaction.atomic
def dispatch_and_invoice(order, invoice_date, dc_number="", vehicle_number="", eway_bill=""):
    if hasattr(order, "invoice"):
        raise DispatchError(f"{order.number} is already invoiced ({order.invoice.number}).")
    if order.status != "Ready to dispatch":
        raise DispatchError(f"{order.number} is not ready: every job card must pass QC first.")
    company = CompanyProfile.get()
    customer = order.customer
    taxable = sum((i.amount for i in order.items.all()), Decimal("0"))
    tax = gst_split(taxable, company.state, customer.state, company.gst_rate)
    gross = taxable + tax["cgst"] + tax["sgst"] + tax["igst"]
    total = gross.quantize(Decimal("1"), rounding=ROUND_HALF_UP)
    fy = financial_year(invoice_date)
    inv = Invoice.objects.create(
        number=next_number(Invoice, f"INV/{fy}/"), order=order, customer=customer, date=invoice_date,
        due_date=invoice_date + timedelta(days=customer.payment_terms_days),
        dc_number=dc_number or next_number(Invoice, f"DC/{fy}/", field="dc_number"),
        vehicle_number=vehicle_number, eway_bill=eway_bill, place_of_supply=customer.state,
        taxable=taxable, round_off=total - gross, total=total, **tax)
    for i in order.items.all():
        InvoiceItem.objects.create(invoice=inv, description=i.description, hsn=i.hsn or company.default_hsn,
                                   quantity=i.quantity, rate=i.rate, amount=i.amount)
    return inv
