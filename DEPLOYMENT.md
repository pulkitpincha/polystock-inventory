# Deployment Guide

This app does not need your computer to stay on. Use one of these free-hosted
paths.

## Option A: Render + Supabase

Use this when you want GitHub-based deploys and a hosted Postgres database.

1. Create a GitHub repository and push this project.
2. Create a Supabase project.
3. Copy the Supabase Postgres connection string.
4. In Render, create a new Blueprint from the GitHub repo.
5. When Render asks for `DATABASE_URL`, paste the Supabase connection string.
6. Deploy.
7. Log in with the seeded admin user and immediately change production
   passwords before entering real inventory data.

The repo includes `render.yaml`, so Render already knows the build and start
commands:

```text
Build command: pip install -r requirements.txt
Start command: gunicorn "polystock:create_app()"
```

Use this shape for a free MVP, not as a no-backups production database. Keep
regular exports.

## Option B: PythonAnywhere

Use this when you want the simplest fully free Flask host and are comfortable
with SQLite for a small internal inventory app.

1. Create a free PythonAnywhere account.
2. Upload or clone this project into your PythonAnywhere files.
3. Create a virtualenv and install dependencies:

```bash
pip install -r requirements.txt
```

4. Create a manual Flask web app.
5. Set the WSGI file to import this repo's `wsgi.py`.
6. Add a production `SECRET_KEY` in the web app environment.
7. Reload the web app.
8. Log in with the seeded admin user and immediately change production
   passwords before entering real inventory data.

Leave `DATABASE_URL` unset for SQLite on PythonAnywhere.
