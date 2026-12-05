from datetime import date
from decimal import Decimal
from io import StringIO

from django.core.exceptions import ValidationError
from django.core.management import call_command
from django.test import TestCase

from .models import Allowance, Deduction, Employee, Payslip
from .services import run_payroll


class PayrollTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.employee = Employee.objects.create(name="Aline Uwase", email="aline@example.rw", position="Accountant",
                                               department="Finance", base_salary=Decimal("500000"),
                                               hired_on=date(2024, 1, 10))

    def test_pages_render(self):
        for url in ["/", "/employees/", "/employees/%s/" % self.employee.pk, "/payslips/", "/payroll/run/"]:
            self.assertEqual(self.client.get(url).status_code, 200, url)

    def test_employee_salary_validation(self):
        response = self.client.post("/employees/new/", {
            "name": "Bad", "email": "bad@example.rw", "position": "Clerk", "department": "Ops",
            "base_salary": "-1", "hired_on": "2024-01-01", "active": "1"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(Employee.objects.count(), 1)
        self.assertContains(response, "cannot be negative")

    def test_allowance_and_deduction(self):
        Allowance.objects.create(employee=self.employee, name="Transport", amount=Decimal("50000"))
        Deduction.objects.create(employee=self.employee, name="PAYE", amount=Decimal("30000"))
        self.assertEqual(self.employee.allowances.count(), 1)
        self.assertEqual(self.employee.deductions.count(), 1)

    def test_run_payroll_computes_net(self):
        Allowance.objects.create(employee=self.employee, name="Transport", amount=Decimal("50000"))
        Deduction.objects.create(employee=self.employee, name="PAYE", amount=Decimal("30000"))
        created, skipped = run_payroll("2026-11")
        self.assertEqual((created, skipped), (1, 0))
        slip = Payslip.objects.get()
        self.assertEqual(slip.net, Decimal("520000.00"))
        self.assertEqual(slip.month, "2026-11")

    def test_run_payroll_skips_existing(self):
        run_payroll("2026-11")
        created, skipped = run_payroll("2026-11")
        self.assertEqual((created, skipped), (0, 1))
        self.assertEqual(Payslip.objects.count(), 1)

    def test_invalid_month_rejected(self):
        with self.assertRaises(ValidationError):
            run_payroll("11-2026")

    def test_mark_payslip_paid(self):
        run_payroll("2026-11")
        slip = Payslip.objects.get()
        self.client.post("/payslips/%s/" % slip.pk, {"action": "pay"})
        slip.refresh_from_db()
        self.assertTrue(slip.paid)

    def test_negative_net_rejected(self):
        slip = Payslip(employee=self.employee, month="2026-11", base=100, allowances=0, deductions=200, net=-100)
        with self.assertRaises(ValidationError):
            slip.full_clean()

    def test_seed_is_idempotent(self):
        out = StringIO()
        call_command("seed", stdout=out)
        first = Payslip.objects.count()
        call_command("seed", stdout=out)
        self.assertEqual(Payslip.objects.count(), first)
        self.assertGreaterEqual(Employee.objects.count(), 6)