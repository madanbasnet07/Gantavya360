# Gantavya360

Public catalog API routes and filtering examples: [Core API documentation](docs/CORE_API_IMPLEMENTATION.md).

A Machine Learning-based integrated travel planning and personalized tourism recommendation system for Nepal. Developed as a BIT (Hons) final-year project.

## Backend foundation

The Django REST Framework backend lives in `backend/` and uses a modular monolith structure. It currently provides versioned health endpoints and a custom user model; domain models and Supabase connectivity are planned for the next phase.

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
.\.venv\Scripts\python.exe backend\manage.py check
.\.venv\Scripts\python.exe backend\manage.py migrate
.\.venv\Scripts\python.exe backend\manage.py runserver
```

Health checks: `GET http://127.0.0.1:8000/api/v1/health/` and `GET http://127.0.0.1:8000/api/v1/`.
