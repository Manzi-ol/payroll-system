from datetime import date

from django.contrib import messages
from django.core.exceptions import ValidationError
from django.db import IntegrityError
from django.shortcuts import get_object_or_404, redirect, render

from .models import Allowance, Deduction, Employee, Payslip
from .services import run_payroll


def opts(items, selected=None):
    return [{"value": str(i.pk), "label": str(i), "selected": str(i.pk) == str(selected or "")} for i in items]


def form_page(request, title, fields, save, cancel):
    if request.method == "POST":
        data = {f["name"]: request.POST.get(f["name"], "").strip() for f in fields}
        try:
            messages.success(request, "Saved successfully.")
            return redirect(save(data))
        except (ValidationError, ValueError, IntegrityError) as exc:
            if hasattr(exc, "messages"):
                message = exc.messages[0]
            elif "UNIQUE constraint failed" in str(exc):
                message = "That record already exists."
            else:
                message = str(exc) or "Please check the form."
            messages.error(request, message)
            for field in fields:
                if field["name"] in data:
                    field["value"] = data[field["name"]]
    return render(request, "form.html", {"title": title, "fields": fields, "cancel": cancel})


def table(request, title, columns, rows, add_url=None, subtitle=""):
    return render(request, "list.html", {"title": title, "columns": columns, "rows": rows,
                                         "add_url": add_url, "subtitle": subtitle})


def home(request):
    employees = Employee.objects.all()
    payslips = Payslip.objects.all()
    month = date.today().strftime("%Y-%m")
    return render(request, "index.html", {
        "employees": employees.count(), "active": employees.filter(active=True).count(),
        "payslips": payslips.count(), "month": month,
        "month_total": sum((p.net for p in payslips.filter(month=month)), 0),
        "recent": payslips.select_related("employee")[:6],
    })


def employees(request):
    rows = [{"cells": [e.name, e.position, e.department, e.base_salary, "Active" if e.active else "Inactive"],
             "actions": [{"label": "Open", "url": "/employees/%s/" % e.pk}]}
            for e in Employee.objects.order_by("name")]
    return table(request, "Employees", ["Name", "Position", "Department", "Base salary", "Status"], rows,
                 "/employees/new/", "Everyone on the payroll.")


def employee_new(request):
    fields = [
        {"name": "name", "label": "Full name", "required": True},
        {"name": "email", "label": "Email", "type": "email", "required": True},
        {"name": "position", "label": "Position", "required": True},
        {"name": "department", "label": "Department", "required": True},
        {"name": "base_salary", "label": "Base salary (RWF)", "type": "number", "step": "0.01", "required": True},
        {"name": "hired_on", "label": "Hire date", "type": "date", "required": True},
        {"name": "active", "label": "Active", "type": "select", "options": [
            {"value": "1", "label": "Yes", "selected": True}, {"value": "0", "label": "No"}]},
    ]

    def save(data):
        employee = Employee(name=data["name"], email=data["email"], position=data["position"],
                            department=data["department"], base_salary=data["base_salary"],
                            hired_on=data["hired_on"], active=data["active"] == "1")
        employee.full_clean()
        employee.save()
        return "/employees/%s/" % employee.pk
    return form_page(request, "New employee", fields, save, "/employees/")


def employee_detail(request, pk):
    employee = get_object_or_404(Employee, pk=pk)
    allowances = employee.allowances.order_by("name")
    deductions = employee.deductions.order_by("name")
    return render(request, "employee_detail.html", {
        "employee": employee, "allowances": allowances, "deductions": deductions,
        "allowance_total": sum((a.amount for a in allowances), 0),
        "deduction_total": sum((d.amount for d in deductions), 0),
        "payslips": employee.payslips.order_by("-month"),
    })


def allowance_new(request, pk):
    employee = get_object_or_404(Employee, pk=pk)
    fields = [{"name": "name", "label": "Allowance name", "required": True},
              {"name": "amount", "label": "Amount (RWF)", "type": "number", "step": "0.01", "required": True}]

    def save(data):
        item = Allowance(employee=employee, name=data["name"], amount=data["amount"])
        item.full_clean()
        item.save()
        return "/employees/%s/" % employee.pk
    return form_page(request, "Add allowance for %s" % employee.name, fields, save, "/employees/%s/" % employee.pk)


def deduction_new(request, pk):
    employee = get_object_or_404(Employee, pk=pk)
    fields = [{"name": "name", "label": "Deduction name", "required": True},
              {"name": "amount", "label": "Amount (RWF)", "type": "number", "step": "0.01", "required": True}]

    def save(data):
        item = Deduction(employee=employee, name=data["name"], amount=data["amount"])
        item.full_clean()
        item.save()
        return "/employees/%s/" % employee.pk
    return form_page(request, "Add deduction for %s" % employee.name, fields, save, "/employees/%s/" % employee.pk)


def payroll_run(request):
    fields = [{"name": "month", "label": "Month (YYYY-MM)", "value": date.today().strftime("%Y-%m"), "required": True}]

    def save(data):
        created, skipped = run_payroll(data["month"])
        messages.success(request, "Generated %d payslips, skipped %d already present." % (created, skipped))
        return "/payslips/?month=%s" % data["month"]
    return form_page(request, "Run monthly payroll", fields, save, "/payslips/")


def payslips(request):
    month = request.GET.get("month", "")
    queryset = Payslip.objects.select_related("employee")
    if month:
        queryset = queryset.filter(month=month)
    rows = [{"cells": [p.employee.name, p.month, p.base, p.allowances, p.deductions, p.net,
                       "Paid" if p.paid else "Pending"],
             "actions": [{"label": "Open", "url": "/payslips/%s/" % p.pk}]} for p in queryset]
    return table(request, "Payslips", ["Employee", "Month", "Base", "Allowances", "Deductions", "Net", "Status"],
                 rows, None, "Filter with ?month=YYYY-MM. Amounts in RWF.")


def payslip_detail(request, pk):
    payslip = get_object_or_404(Payslip.objects.select_related("employee"), pk=pk)
    if request.method == "POST" and request.POST.get("action") == "pay" and not payslip.paid:
        payslip.paid = True
        payslip.save(update_fields=["paid"])
        messages.success(request, "Payslip marked as paid.")
        return redirect("/payslips/%s/" % pk)
    pairs = [("Employee", payslip.employee.name), ("Position", payslip.employee.position),
             ("Month", payslip.month), ("Base salary", "%s RWF" % payslip.base),
             ("Allowances", "%s RWF" % payslip.allowances), ("Deductions", "%s RWF" % payslip.deductions),
             ("Net pay", "%s RWF" % payslip.net), ("Status", "Paid" if payslip.paid else "Pending")]
    actions = [] if payslip.paid else [{"label": "Mark as paid", "value": "pay"}]
    return render(request, "detail.html", {"title": "Payslip", "pairs": pairs, "actions": actions,
                                           "back": "/payslips/"})