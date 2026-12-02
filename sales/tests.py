from datetime import date, timedelta
from decimal import Decimal as D

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from billing.models import Invoice, financial_year
from billing.services import DispatchError, dispatch_and_invoice, gst_split
from masters.models import Customer, Material, Process
from masters.templatetags.erp import inr
from production import services as prod
from sales.models import Quote, QuoteLine, SalesOrder
from sales.services import WorkflowError, convert_quote_to_order, release_order


class Base(TestCase):
    def setUp(self):
        call_command("setup_finepunch", verbosity=0)
        self.p = {p.name: p for p in Process.objects.all()}
        self.ka = Customer.objects.create(name="KA Buyer", state="Karnataka")
        self.tn = Customer.objects.create(name="TN Buyer", state="Tamil Nadu")
        self.ms2 = Material.objects.create(grade="MS", thickness_mm=D("2"), rate_per_kg=D("70"), reorder_level_kg=100)
        from inventory.models import StockMovement
        StockMovement.record(self.ms2, StockMovement.RECEIPT, D("500"))

    def make_quote(self, customer, qty=10, procs=("Shearing", "Bending", "Powder coating")):
        q = Quote.objects.create(number="QT-0001", customer=customer, date=date(2026, 12, 1), valid_until=date(2026, 12, 15))
        line = QuoteLine.objects.create(quote=q, description="Bracket", grade="MS", thickness_mm=D("2"),
                                        length_mm=D("1000"), width_mm=D("500"), quantity=qty, bends=4, margin_pct=D("20"))
        line.processes.set([self.p[n] for n in procs])
        return q, line


class CostingTests(Base):
    def test_line_costing(self):
        _, line = self.make_quote(self.ka)
        # 1000 x 500 x 2 mm MS = 7.85 kg; material at ₹70/kg = 549.50
        self.assertEqual(line.blank_weight_kg, D("7.85"))
        self.assertEqual(line.material_cost, D("549.50"))
        # Shearing 4 + bending 8 x 4 + powder coat 140 x 1.0 m² = 176
        self.assertEqual(line.process_cost, D("176"))
        self.assertEqual(line.unit_price, D("870.60"))  # (549.5 + 176) x 1.2
        self.assertEqual(line.line_total, D("8706.00"))

    def test_default_rate_when_material_not_stocked(self):
        _, line = self.make_quote(self.ka)
        line.grade, line.thickness_mm = "AL", D("3")
        self.assertEqual(line.material_cost, line.blank_weight_kg * D("260"))


class WorkflowTests(Base):
    def test_quote_to_invoice_intrastate(self):
        q, line = self.make_quote(self.ka)
        order = convert_quote_to_order(q, po_number="PO1")
        self.assertEqual(q.status, Quote.WON)
        self.assertEqual(order.items.get().rate, D("870.60"))
        self.assertIs(convert_quote_to_order(q), order)  # idempotent
        self.assertEqual(order.status, "Open")

        jobs, warnings = release_order(order)
        self.assertEqual(warnings, [])
        job = jobs[0]
        self.assertEqual(job.route, ["cutting", "bending", "finishing", "assembly", "qc"])
        self.ms2.refresh_from_db()
        self.assertEqual(self.ms2.stock_kg, D("421.50"))  # 500 - 7.85 x 10
        with self.assertRaises(WorkflowError):
            release_order(order)

        with self.assertRaises(DispatchError):
            dispatch_and_invoice(order, date(2026, 12, 2))
        while job.stage != "qc":
            prod.advance(job)
        prod.qc_reject(job, note="burr on edge")
        self.assertEqual((job.stage, job.qc_rejects), ("assembly", 1))
        prod.advance(job)
        prod.advance(job)
        self.assertTrue(job.is_ready)
        self.assertEqual(SalesOrder.objects.get(pk=order.pk).status, "Ready to dispatch")

        inv = dispatch_and_invoice(order, date(2026, 12, 2), vehicle_number="KA01")
        self.assertEqual(inv.number, "INV/26-27/0001")
        self.assertEqual(inv.dc_number, "DC/26-27/0001")
        self.assertEqual(inv.taxable, D("8706.00"))
        self.assertEqual((inv.cgst, inv.sgst, inv.igst), (D("783.54"), D("783.54"), D("0")))
        self.assertEqual(inv.total, D("10273"))
        self.assertEqual(inv.round_off, D("-0.08"))
        self.assertEqual(inv.due_date, date(2027, 1, 1))
        self.assertEqual(SalesOrder.objects.get(pk=order.pk).status, "Dispatched")

    def test_interstate_uses_igst(self):
        self.assertEqual(gst_split(D("1000"), "Karnataka", "Tamil Nadu", D("18")),
                         {"cgst": D("0"), "sgst": D("0"), "igst": D("180.00")})

    def test_missing_material_warns(self):
        q, line = self.make_quote(self.tn)
        line.grade = "SS"
        line.save()
        _, warnings = release_order(convert_quote_to_order(q))
        self.assertIn("No stock item", warnings[0])


class HelperTests(TestCase):
    def test_financial_year(self):
        self.assertEqual(financial_year(date(2026, 3, 31)), "25-26")
        self.assertEqual(financial_year(date(2026, 4, 1)), "26-27")

    def test_inr(self):
        self.assertEqual(inr(1234567), "₹12,34,567")
        self.assertEqual(inr(D("1500.5"), 2), "₹1,500.50")


class PageTests(TestCase):
    """Every screen renders for a signed-in user, with demo data loaded."""

    def setUp(self):
        call_command("setup_finepunch", demo=True, verbosity=0)
        self.user = get_user_model().objects.create_user("staff", password="x-pass-123")
        self.client.force_login(self.user)

    def test_login_required(self):
        self.client.logout()
        r = self.client.get(reverse("dashboard"))
        self.assertEqual(r.status_code, 302)

    def test_pages_render(self):
        q = Quote.objects.first()
        o = SalesOrder.objects.first()
        m = Material.objects.first()
        from production.models import JobCard
        j = JobCard.objects.first()
        c = Customer.objects.first()
        urls = [reverse(n) for n in ["dashboard", "quote_list", "quote_new", "order_list", "order_new", "customer_list",
                                     "customer_new", "board", "stock_list", "material_new", "invoice_list"]]
        urls += [reverse("quote_edit", args=[q.pk]), reverse("order_detail", args=[o.pk]),
                 reverse("job_detail", args=[j.pk]), reverse("material_edit", args=[m.pk]),
                 reverse("stock_move", args=[m.pk, "receipt"]), reverse("customer_edit", args=[c.pk])]
        for url in urls:
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, 200)

    def test_quote_form_post_and_dispatch_flow(self):
        c = Customer.objects.first()
        proc = Process.objects.get(name="Bending")
        data = {"customer": c.pk, "enquiry_ref": "", "date": "2026-12-01", "valid_until": "2026-12-15", "status": "draft",
                "notes": "", "lines-TOTAL_FORMS": "1", "lines-INITIAL_FORMS": "0", "lines-MIN_NUM_FORMS": "0",
                "lines-MAX_NUM_FORMS": "1000", "lines-0-description": "Cover", "lines-0-grade": "MS",
                "lines-0-thickness_mm": "1.5", "lines-0-length_mm": "400", "lines-0-width_mm": "300",
                "lines-0-quantity": "5", "lines-0-bends": "2", "lines-0-margin_pct": "20", "lines-0-processes": [proc.pk]}
        r = self.client.post(reverse("quote_new"), data)
        self.assertEqual(r.status_code, 302)
        q = Quote.objects.get(lines__description="Cover")
        self.assertEqual(q.lines.get().processes.get(), proc)

        ready = next(o for o in SalesOrder.objects.all() if o.status == "Ready to dispatch")
        r = self.client.post(reverse("order_dispatch", args=[ready.pk]), {"invoice_date": timezone.localdate().isoformat()})
        inv = Invoice.objects.get(order=ready)
        self.assertRedirects(r, inv.get_absolute_url())
        self.assertEqual(self.client.get(inv.get_absolute_url()).status_code, 200)
        self.client.post(reverse("invoice_paid", args=[inv.pk]), {"payment_ref": "UTR1"})
        inv.refresh_from_db()
        self.assertIsNotNone(inv.paid_on)

    def test_job_action_ignores_offsite_next(self):
        from production.models import JobCard
        j = JobCard.objects.filter(step=0).first() or JobCard.objects.first()
        r = self.client.post(reverse("job_action", args=[j.pk, "back"]), {"next": "https://evil.example/"})
        self.assertEqual(r.url, reverse("board"))

    def test_overdue_due_date_flags_job(self):
        from production.models import JobCard
        j = JobCard.objects.exclude(step__gte=99).first()
        j.due_date = timezone.localdate() - timedelta(days=1)
        j.save()
        self.assertEqual(j.is_late, not j.is_ready)
