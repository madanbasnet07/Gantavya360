# Dataset Import

Phase 10: destination score fields now preserve fractional source values previously truncated by integer imports. DestinationTag rows are populated from existing comma-separated tags. Opening-hour observations are imported without promotion; full attraction source snapshots preserve missing values, candidate coordinates, conflicts, fee notes and estimates in EvidenceObservation. End-of-day `24:00` remains in source evidence with null typed closing time. Repeat imports preserve the same tag/schedule/evidence counts. Current counts: 515 destinations, 1,588 tags, 30 attractions, 22 opening observations, 82 evidence observations, 90 fee-category rows, 30 access rules, 279 routes and 837 fares. Existing command counters still label existing updated rows as unchanged; use database assertions for idempotency rather than interpreting those counters as a change audit.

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
