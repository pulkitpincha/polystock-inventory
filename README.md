# PolyStock Inventory Manager

PolyStock is a Flask-based internal inventory system for polymer stock, dispatches, repacking, excess material, and weighted average costing.

## Local Setup

Python is required. On Windows, install Python 3.11+ and make sure `python` is available on PATH.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
python app.py
```

Open `http://127.0.0.1:5000`.

If `uv` is available, you can also run:

```powershell
.\start-polystock.ps1
```

Seeded users:

| Role | Username | Password |
|---|---|---|
| Admin | `admin` | `admin123` |
| Worker | `worker` | `worker123` |
| Viewer | `viewer` | `viewer123` |
| Accountant | `accountant` | `accountant123` |

Change these passwords before using real company data.

## Deployment Shape

The app uses SQLite by default and switches to Postgres when `DATABASE_URL` is set.

Recommended free MVP deployment if you want Git-based deploys:

- GitHub repo
- Render web service running this Flask app
- Supabase Postgres via `DATABASE_URL`
- Regular Excel exports as backups

Free tiers can change and should not be treated as mission-critical storage. Keep backups.

The included `render.yaml` sets the free Render web service, installs
`requirements.txt`, starts Gunicorn, generates `SECRET_KEY`, and asks Render for
`DATABASE_URL` during setup.

If you want the simplest fully free host for a small internal Flask app, use
PythonAnywhere instead. It can run this app from `wsgi.py` with SQLite storage on
your PythonAnywhere account, so you do not need a separate database service. Use
the free `your-username.pythonanywhere.com` domain and set a strong `SECRET_KEY`
in the web app environment before entering real company data.

## Core Rules

- Stock is calculated from active transaction rows.
- Deleted transaction rows are soft-deleted via `is_active = false`.
- Workers only access dispatch pages.
- Excess stock uses item codes ending in `-X`.
- Repacking output inherits the source lot cost.
- Blocked dispatches are logged in `dispatch_attempt_logs`.
