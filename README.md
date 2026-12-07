# Payroll System

> Project #65 - [Manzi's 100 GitHub Projects Roadmap](https://github.com/Manzi-ol)

A Django + SQLite payroll desk for a small Rwandan company. Keep employee
records, add allowances and deductions, then generate monthly payslips in one
run.

## Features

- Employee registry with position, department, base salary and hire date
- Per-employee allowances (transport, housing, airtime) and deductions (PAYE, RSSB)
- Monthly payroll run that creates one payslip per active employee
- Payslip totals computed with Decimal arithmetic: base + allowances - deductions
- Re-running a month skips existing payslips instead of duplicating them
- Payslip list filtered by month, detail page and mark-as-paid action
- Month format and non-negative net pay validation
- Dashboard, demo seeder and Django admin

## Install and run

```bash
python -m venv .venv
.venv\Scripts\activate        # Windows
source .venv/bin/activate      # macOS / Linux
pip install -r requirements.txt
python manage.py migrate --run-syncdb
python manage.py seed
python manage.py runserver
```

Open http://127.0.0.1:8000.

## Demo data and login

`python manage.py seed` creates six employees with allowances and deductions,
then generates payslips for the current and previous month. It is safe to run
twice. Public pages need no login. The Django admin at `/admin/` needs your own
`createsuperuser` account.

## Test

```bash
python manage.py test
```

## Structure

| Path | Purpose |
|------|---------|
| `manage.py` | Django entry point |
| `config/settings.py` | Settings and SQLite database |
| `app/models.py` | Employee, Allowance, Deduction, Payslip |
| `app/services.py` | Payroll calculation and generation |
| `app/views.py` | Dashboard, employee CRUD, payroll run |
| `app/urls.py` | App routes |
| `app/tests.py` | Model and view tests |
| `app/management/commands/seed.py` | Demo data seeder |
| `templates/` | Server-rendered pages |
| `app/static/style.css` | Styling |

---

Built by [Manzi](https://github.com/Manzi-ol) - Phase 4: Full Stack & Impact.

## Deploy

[![Deploy to Render](https://render.com/images/deploy-to-render-button.svg)](https://render.com/deploy?repo=https://github.com/Manzi-ol/payroll-system)

The repo ships a `render.yaml` blueprint, a `Procfile`, and a `Dockerfile`, so it can run on any container host:

```bash
docker build -t payroll-system .
docker run -p 8000:8000 -e PORT=8000 payroll-system
```
