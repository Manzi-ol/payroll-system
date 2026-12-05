from datetime import date
from decimal import Decimal

from django.core.management.base import BaseCommand

from app.models import Allowance, Deduction, Employee
from app.services import run_payroll


class Command(BaseCommand):
    help = "Create demo payroll data."

    def handle(self, *args, **options):
        people = [
            ("Aline Uwase", "aline@example.rw", "Accountant", "Finance", "650000"),
            ("Eric Niyonzima", "eric@example.rw", "Driver", "Operations", "320000"),
            ("Diane Mukamana", "diane@example.rw", "Sales lead", "Sales", "720000"),
            ("Jean Bosco", "jean@example.rw", "Warehouse clerk", "Logistics", "380000"),
            ("Claudine Uwera", "claudine@example.rw", "HR officer", "People", "560000"),
            ("Patrick Habimana", "patrick@example.rw", "Developer", "Technology", "900000"),
        ]
        for index, (name, email, position, department, salary) in enumerate(people):
            employee, _ = Employee.objects.get_or_create(email=email, defaults={
                "name": name, "position": position, "department": department,
                "base_salary": Decimal(salary), "hired_on": date(2022 + index % 3, 1 + index % 12, 5)})
            Allowance.objects.get_or_create(employee=employee, name="Transport", defaults={"amount": Decimal("50000")})
            Allowance.objects.get_or_create(employee=employee, name="Housing", defaults={"amount": Decimal("100000")})
            Deduction.objects.get_or_create(employee=employee, name="PAYE", defaults={"amount": Decimal("45000")})
            Deduction.objects.get_or_create(employee=employee, name="RSSB", defaults={"amount": Decimal("25000")})
        this_month = date.today().strftime("%Y-%m")
        last_month = (date.today().replace(day=1) - date.resolution).strftime("%Y-%m")
        for month in (last_month, this_month):
            run_payroll(month)
        self.stdout.write("Seeded %d employees and %d payslips." % (Employee.objects.count(), run_payroll(this_month)[0]))