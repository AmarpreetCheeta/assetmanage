# Multi-Company Asset Management

A Django asset management system for any industry. It includes company-scoped logins, role-based access, assets, custom fields, custom reports, Excel/CSV downloads, maintenance, assignments, audits, and standard reference data.

## Run locally

```powershell
python -m pip install -r requirements.txt
python manage.py migrate
python manage.py seed_demo
python manage.py runserver
```

In this Codex workspace, Django is installed in `.vendor`, so use:

```powershell
& 'C:\Users\CEINDIA\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe' manage.py runserver
```

Demo logins after `seed_demo`:

- `admin@acme.test` / `DemoPass123!`
- `manager@zen.test` / `DemoPass123!`

Each user only sees records for their own company unless they are a Django superuser.
