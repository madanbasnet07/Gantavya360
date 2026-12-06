# Django Backend Setup

Use the existing virtual environment; do not recreate it or reinstall ML dependencies.

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
.\.venv\Scripts\python.exe backend\manage.py check
.\.venv\Scripts\python.exe backend\manage.py migrate
.\.venv\Scripts\python.exe backend\manage.py runserver
```

Development uses SQLite. Production must set `DEBUG=False` and configure PostgreSQL/Supabase with `DB_ENGINE`, `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST` and `DB_PORT`; settings intentionally raise an error instead of silently falling back to SQLite.

Initial endpoints:

- `GET /api/v1/health/` → `{"status":"ok","service":"ganttavya360-api"}`
- `GET /api/v1/` → API service/version/status metadata

The custom user model is `accounts.User`; it is configured before domain migrations are introduced.
