from django.contrib import admin

from .models import Allowance, Deduction, Employee, Payslip

admin.site.register([Employee, Allowance, Deduction, Payslip])