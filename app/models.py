import re
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.db import models

MONTH_RE = re.compile(r"^\d{4}-(0[1-9]|1[0-2])$")


class Employee(models.Model):
    name = models.CharField(max_length=80)
    email = models.EmailField(unique=True)
    position = models.CharField(max_length=60)
    department = models.CharField(max_length=60)
    base_salary = models.DecimalField(max_digits=12, decimal_places=2)
    hired_on = models.DateField()
    active = models.BooleanField(default=True)

    def __str__(self):
        return "%s (%s)" % (self.name, self.position)

    def clean(self):
        if self.base_salary is not None and self.base_salary < 0:
            raise ValidationError("Base salary cannot be negative.")


class Allowance(models.Model):
    employee = models.ForeignKey(Employee, on_delete=models.CASCADE, related_name="allowances")
    name = models.CharField(max_length=60)
    amount = models.DecimalField(max_digits=10, decimal_places=2)

    def clean(self):
        if self.amount is not None and self.amount <= 0:
            raise ValidationError("Allowance must be greater than zero.")


class Deduction(models.Model):
    employee = models.ForeignKey(Employee, on_delete=models.CASCADE, related_name="deductions")
    name = models.CharField(max_length=60)
    amount = models.DecimalField(max_digits=10, decimal_places=2)

    def clean(self):
        if self.amount is not None and self.amount <= 0:
            raise ValidationError("Deduction must be greater than zero.")


class Payslip(models.Model):
    employee = models.ForeignKey(Employee, on_delete=models.CASCADE, related_name="payslips")
    month = models.CharField(max_length=7)
    base = models.DecimalField(max_digits=12, decimal_places=2)
    allowances = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    deductions = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    net = models.DecimalField(max_digits=12, decimal_places=2)
    paid = models.BooleanField(default=False)
    generated_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-month", "employee__name"]
        constraints = [models.UniqueConstraint(fields=["employee", "month"], name="unique_payslip_month")]

    def clean(self):
        if not MONTH_RE.match(self.month or ""):
            raise ValidationError("Month must use YYYY-MM format.")
        if self.net is not None and self.net < 0:
            raise ValidationError("Net pay cannot be negative.")

    def __str__(self):
        return "%s %s" % (self.employee.name, self.month)