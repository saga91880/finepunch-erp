"""Load Fine Punch's process rates and machines; optionally add demo data.

    python manage.py setup_finepunch          # masters only, safe to re-run
    python manage.py setup_finepunch --demo   # plus sample customers, quotes, orders
"""
from datetime import timedelta
from decimal import Decimal as D

from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from masters.models import CompanyProfile, Customer, Machine, Material, Process

PROCESSES = [  # name, stage, rate (₹), unit
    ("Shearing", "cutting", "4", "piece"),
    ("Laser cutting", "cutting", "45", "piece"),
    ("CNC punching", "punching", "30", "piece"),
    ("Bending", "bending", "8", "bend"),
    ("Robotic welding", "welding", "60", "piece"),
    ("Powder coating", "finishing", "140", "sqm"),
    ("Hot-dip galvanizing", "finishing", "25", "kg"),
    ("Assembly", "assembly", "15", "piece"),
]
MACHINES = [  # from the capabilities listed on finepunch.in
    ("Yawei shear", "cutting", "13 kW shearing machine"),
    ("Laser cutter", "cutting", "Bevel laser cutting"),
    ("Muratec turret punch", "punching", "30T, 54 stations, 2500 x 1250 sheet, up to 3 mm"),
    ("Press brake 35T", "bending", "CNC press brake"),
    ("Press brake 200T", "bending", "CNC press brake, bend length up to 4 m"),
    ("YASAKA welding robot", "welding", "15 kVA, 3-axis, up to 20 mm"),
    ("Manual MIG bay", "welding", ""),
    ("Powder coating line", "finishing", ""),
    ("Assembly bay", "assembly", ""),
    ("QC bench", "qc", ""),
]


class Command(BaseCommand):
    help = "Set up Fine Punch process rates and machines; --demo adds sample data."

    def add_arguments(self, parser):
        parser.add_argument("--demo", action="store_true", help="Add sample customers, materials, quotes and orders.")

    @transaction.atomic
    def handle(self, *args, demo=False, **opts):
        CompanyProfile.get()
        for i, (name, stage, rate, unit) in enumerate(PROCESSES):
            Process.objects.get_or_create(name=name, defaults={"stage": stage, "rate": D(rate), "unit": unit, "sort": i})
        for name, stage, details in MACHINES:
            Machine.objects.get_or_create(name=name, defaults={"stage": stage, "details": details})
        self.stdout.write(self.style.SUCCESS(f"{len(PROCESSES)} processes and {len(MACHINES)} machines ready."))
        if demo:
            self.demo()

    def demo(self):
        from inventory.models import StockMovement
        from production import services as prod
        from sales.models import Quote, QuoteLine
        from sales.services import convert_quote_to_order, release_order

        if Customer.objects.filter(name__startswith="Sample").exists():
            self.stdout.write("Demo data already present; skipped.")
            return
        today = timezone.localdate()
        c1 = Customer.objects.create(name="Sample Electricals Pvt Ltd", contact_person="R. Kumar", city="Bengaluru",
                                     state="Karnataka", gstin="29AAAAA0000A1Z5", payment_terms_days=30)
        c2 = Customer.objects.create(name="Sample Solar Systems", contact_person="S. Iyer", city="Chennai",
                                     state="Tamil Nadu", gstin="33BBBBB0000B1Z3", payment_terms_days=45)
        for grade, thk, desc, stock, reorder, rate in [
            ("MS", "1.5", "CRCA sheet", 1850, 800, "68"), ("MS", "2", "CRCA sheet", 900, 800, "67"),
            ("GI", "2", "GI sheet Z120", 2400, 1000, "78"), ("AL", "2", "Aluminium 5052", 180, 150, "260"),
        ]:
            m = Material.objects.create(grade=grade, thickness_mm=D(thk), description=desc, rate_per_kg=D(rate),
                                        reorder_level_kg=reorder)
            StockMovement.record(m, StockMovement.ADJUST, D(stock), reference="Opening stock")
        procs = {p.name: p for p in Process.objects.all()}

        def quote(customer, number, status, lines):
            q = Quote.objects.create(number=number, customer=customer, date=today - timedelta(days=5),
                                     valid_until=today + timedelta(days=10), status=status)
            for desc, grade, thk, L, W, qty, bends, names in lines:
                ql = QuoteLine.objects.create(quote=q, description=desc, grade=grade, thickness_mm=D(thk),
                                              length_mm=D(L), width_mm=D(W), quantity=qty, bends=bends)
                ql.processes.set([procs[n] for n in names])
            return q

        q1 = quote(c1, "QT-0001", Quote.SENT, [("LT panel enclosure door", "MS", "2", 1200, 600, 40, 4,
                                                 ["Shearing", "CNC punching", "Bending", "Powder coating"])])
        quote(c2, "QT-0002", Quote.SENT, [("Solar module mounting rail", "GI", "2", 3000, 160, 300, 2,
                                            ["Shearing", "CNC punching", "Bending"])])
        q3 = quote(c1, "QT-0003", Quote.DRAFT, [("Busbar cover, perforated", "MS", "1.5", 600, 300, 100, 2,
                                                 ["CNC punching", "Bending", "Powder coating"])])
        order = convert_quote_to_order(q1, po_number="PO/4471")
        jobs, _ = release_order(order)
        for _ in range(2):
            prod.advance(jobs[0])
        order3 = convert_quote_to_order(q3, po_number="PO/4402")
        jobs3, _ = release_order(order3)
        while not jobs3[0].is_ready:
            prod.advance(jobs3[0])
        self.stdout.write(self.style.SUCCESS("Demo data added: 2 customers, 4 materials, 3 quotes, 2 orders."))
