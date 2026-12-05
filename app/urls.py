from django.urls import path

from . import views

urlpatterns = [
    path("", views.home, name="home"),
    path("employees/", views.employees, name="employees"),
    path("employees/new/", views.employee_new, name="employee_new"),
    path("employees/<int:pk>/", views.employee_detail, name="employee_detail"),
    path("employees/<int:pk>/allowances/new/", views.allowance_new, name="allowance_new"),
    path("employees/<int:pk>/deductions/new/", views.deduction_new, name="deduction_new"),
    path("payroll/run/", views.payroll_run, name="payroll_run"),
    path("payslips/", views.payslips, name="payslips"),
    path("payslips/<int:pk>/", views.payslip_detail, name="payslip_detail"),
]