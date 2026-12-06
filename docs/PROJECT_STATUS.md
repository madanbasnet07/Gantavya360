# Project Status

## Phase 10

Added missing destination tags and reported opening observations; preserved full attraction snapshots as evidence. Fixed fractional-score truncation in the database import and applied the destination migration. Added guest recommendation API using the unchanged local model, fingerprint validation, cached engine loading and database/model consistency checks. Counts: 515 destinations (508 unverified eligible, seven review-required), 1,588 tags, 30 attractions, 22 opening observations, 82 evidence observations, 90 fee categories, 30 access rules, 279 routes, 837 fares. Tests cover import stability, engine equivalence, guest inference, invalid input and missing-model 503. Remaining limitations: source readiness and previous import counters need further hardening; schedules remain reported and snapshots preserve unresolved details. Next: strengthen domain validation before starting planning or budget services.

## Phase 9 — public catalog API

Implemented 13 read-only resources with explicit serializer field allowlists, filters, search, bounded pagination and ordering validation. Added `backend/common/public_api.py`, `backend/common/test_public_api.py`, router configuration and `docs/CORE_API_IMPLEMENTATION.md`. Nine backend tests and all 88 existing tests pass; checks and migration consistency pass. Confirmed 508 unverified destinations and seven review-required records; no verification promotion. Source datasets unchanged. Next: strengthen Phase 8 import completeness/readiness validation before implementing recommendation integration. Phase 9 builds on commit 66d365f; use `git log -1` for latest commit.

Updated: 2026-12-06

## Phase 8 core domain models and imports

Implemented the first database model batch and idempotent `import_project_data` management command. Local SQLite migrations and imports are complete; Supabase, live integrations, itinerary/budget algorithms and frontend remain deferred.

## Phase 7 backend foundation

Initialized the Django REST Framework modular monolith in `backend/` with a custom user model, environment-driven settings, SQLite development configuration, PostgreSQL/Supabase configuration hooks, JWT/DRF/CORS settings, versioned health endpoints, logging, migrations and setup documentation. No domain models, Supabase connection, dataset imports, live integrations or frontend work were added.

## Phase 6 architecture design

Completed the practical modular-Django-monolith architecture and database/API design. Added role flows, provider-neutral status handling, PostgreSQL schema, REST contracts, Mermaid diagrams and an implementation roadmap. No Django project, migrations, Supabase connection, frontend, API integration or model retraining was started.

## API feasibility recorded

Manual API feasibility testing completed in the normal VS Code environment on 2026-12-06 has been documented in `docs/API_INTEGRATION_PLAN.md`. No API integrations were implemented or re-tested in the restricted environment. `.env.example` contains placeholders only; real credentials remain private.

## Hybrid architecture cleanup

The active project now keeps static, evidence-backed inputs only. Live hotels, flights, weather, routing and transport will be integrated later; their status must be represented as `LIVE`, `CACHED`, `VERIFIED`, `ESTIMATED`, or `UNAVAILABLE`.

### Retained in the active project

- Tourism destination raw/processed datasets and recommendation models/scripts.
- Curated 30-attraction registry and fee observations.
- Administrative province, district and local-unit datasets.
- DoTM fare source and processed outputs.
- Active validators, tests, documentation and academic evaluation outputs.

### Archived (reversible)

Moved to `D:\Final Year Project Codebase\Gantavya360-archive-20261206`:

- Nepal OSM PBF and incomplete Overpass caches.
- Himalayan peaks raw/processed datasets.
- Wikidata attraction raw/processed datasets.
- Historical hotel bookings/catalogue raw/processed datasets.
- Kaggle/TourRadar trekking raw, processed and experiment datasets.

Archive size: **420,176,696 bytes (~400.6 MiB)**. No permanent deletion was performed.

## Completed tasks

- Hardened the OSM attraction collector with verified province relation IDs, retries/backoff, delays, User-Agent, JSON validation, caching, split queries, and OSM attribution.
- Verified all seven province relations, including OSM's `Bagamati Province` spelling.
- Reused cached Koshi and Madhesh results; no successful downloads were repeated.
- Added the offline cleaning/shortlisting pipeline and OSM-specific tests.
- Audited the existing curated attraction registry and all major processed datasets without rewriting raw data.
- Re-ran the registry validator and the focused dataset-validation tests.
- Task 1 implementation: upgraded `scripts/validate_attraction_registry.py` to validate status enums, time formats, non-negative fee observations, positive visit durations, and to export actual operational fields/evidence quality in the CSV.
- Hybrid cleanup completed: archived non-essential datasets after reference checks; recommendation inputs, models, curated attractions, administrative data, DoTM fares, tests and evaluation evidence were preserved.
- Recorded successful Open-Meteo, HeiGIT/OpenRouteService, LiteAPI sandbox, ExchangeRate-API, Nepgram and map feasibility results, plus Nepal Rastra Bank timeout and all provider limitations.
- Phase 6 design documents created: `docs/SYSTEM_ARCHITECTURE.md`, `docs/DATABASE_DESIGN.md`, `docs/API_ENDPOINTS.md`, `docs/USER_FLOW.md`, `docs/IMPLEMENTATION_ROADMAP.md`, `docs/diagrams/system_architecture.mmd`, and `docs/diagrams/database_erd.mmd`.
- Phase 7 backend apps created: accounts, geography, destinations, attractions, recommendations, trips, itineraries, budgets, transportation, accommodations, integrations and common.

## Modified and created files

- `fetch_attractions_nepal_filtered.py` — collection and caching fixes.
- `clean_attractions_nepal.py` — cleaning and hub shortlist generation.
- `tests/test_osm_attractions.py` — 11 focused tests.
- `docs/osm_attraction_pipeline.md` — pipeline documentation.
- `docs/PROJECT_STATUS.md` — this status record.
- `datasets/raw/osm_overpass/*.json` — cached discovery, province metadata, Koshi, and Madhesh responses.

## Dataset inventory

| Cache | Raw OSM elements | Usable attractions |
|---|---:|---:|
| Koshi | 1,196 | 88 |
| Madhesh | 58 | 6 |
| Province metadata | 7 | n/a |
| Province discovery | 7 | n/a |

Additional current inventories: attraction registry 30; fee observations 34; hotel catalogue 729 (701 candidates); DoTM fares 280; peaks 480; Wikidata attractions 311; provinces 7; districts 77; local units 775.

Task 1 output: 30 existing attraction records revalidated; 0 new externally verified records added because the current evidence does not support promotion of pending fields. Exported registry CSV now includes actual coordinates, hours, fees, access rules, visit duration, and evidence quality fields.

Final nationwide CSVs are not present yet.

## Test results

- `python scripts/validate_attraction_registry.py`: **valid**, 30 attractions (15 per hub), 0 itinerary-ready, 1 hours conflict.
- Focused suite (`attraction_registry`, OSM, administrative, hotels, DoTM, peaks, Wikidata): **54 passed**.
- Task 1 regression subset with the project interpreter: **18 passed**.
- Full suite with `.venv\\Scripts\\python.exe`: **88 passed**.
- Phase 6 documentation change: no runtime behavior changed; existing suite remains **88 passed**.
- Django checks: **no issues**; initial migrations applied successfully; backend tests: **2 passed**.
- Phase 8: migrations applied; dry-run passed; actual and repeated imports completed; backend tests **4 passed**; existing project suite **88 passed**.
- Full discovery is currently blocked by missing optional `numpy` for `test_recommender.py` and `test_saved_model.py`.

## Current blockers

- Public Overpass endpoint DNS/network failure occurred while prioritizing Bagmati; previous attempts also returned 502/504 capacity errors.
- Bagmati, Gandaki, Lumbini, Karnali, and Sudurpashchim data are therefore not cached yet.

## Latest Git commit

`6caa5d3` — Initialize Django REST backend foundation

## Pending tasks

- Resume Bagmati, then Gandaki, then the remaining provinces when an Overpass endpoint is available.
- Run the cleaner to produce `attractions_nepal_clean.csv` and `shortlist_candidates.csv`.
- Run the completed-data report and full test suite after installing project test dependencies.
- Commit and push the completed work to the configured GitHub remote.

Registry readiness currently remains research-grade rather than production-ready: all 30 records have planning-duration estimates, but all coordinates, access rules, fees and operating hours still require entrance-level evidence; none are itinerary-ready.

## Exact next development step

Add model-backed catalog/evidence serializers and read-only REST endpoints, then add idempotent import assertions to CI.
