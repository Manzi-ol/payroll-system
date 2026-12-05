from decimal import Decimal

from django.core.exceptions import ValidationError

from .models import Employee, MONTH_RE, Payslip


def run_payroll(month):
    if not MONTH_RE.match(month or ""):
        raise ValidationError("Month must use YYYY-MM format.")
    created = 0
    skipped = 0
    for employee in Employee.objects.filter(active=True):
        if Payslip.objects.filter(employee=employee, month=month).exists():
            skipped += 1
            continue
        allowances = sum((item.amount for item in employee.allowances.all()), Decimal("0"))
        deductions = sum((item.amount for item in employee.deductions.all()), Decimal("0"))
        base = employee.base_salary
        Payslip.objects.create(
            employee=employee, month=month, base=base, allowances=allowances,
            deductions=deductions, net=base + allowances - deductions,
        )
        created += 1
    return created, skipped