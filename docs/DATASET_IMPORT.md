# Dataset Import

The idempotent Django command imports preserved processed/curated inputs without modifying source files:

```powershell
.\.venv\Scripts\python.exe backend\manage.py import_project_data --dry-run
.\.venv\Scripts\python.exe backend\manage.py import_project_data
```

Current sources and targets:

- Administrative CSVs → 7 provinces, 77 districts, 753 candidate local units.
- `nepal_destinations_cleaned.csv` → 515 actual rows in this snapshot (the earlier 508 target was a reference count).
- Curated attraction registry → 30 attractions and 90 populated fee-category observations.
- DoTM candidates → 279 routes and 837 fare observations across available fare classes.

The command uses transactions, preserved source identifiers, conflict-preserving observations and skips unresolved parent relationships rather than inventing them. `--dry-run` rolls back all writes. Re-running reports unchanged records and never deletes existing rows.
