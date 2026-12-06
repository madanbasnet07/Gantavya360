# Project Status

Updated: 2026-12-06

## Completed tasks

- Hardened the OSM attraction collector with verified province relation IDs, retries/backoff, delays, User-Agent, JSON validation, caching, split queries, and OSM attribution.
- Verified all seven province relations, including OSM's `Bagamati Province` spelling.
- Reused cached Koshi and Madhesh results; no successful downloads were repeated.
- Added the offline cleaning/shortlisting pipeline and OSM-specific tests.
- Audited the existing curated attraction registry and all major processed datasets without rewriting raw data.
- Re-ran the registry validator and the focused dataset-validation tests.
- Task 1 implementation: upgraded `scripts/validate_attraction_registry.py` to validate status enums, time formats, non-negative fee observations, positive visit durations, and to export actual operational fields/evidence quality in the CSV.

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
- Full discovery is currently blocked by missing optional `numpy` for `test_recommender.py` and `test_saved_model.py`.

## Current blockers

- Public Overpass endpoint DNS/network failure occurred while prioritizing Bagmati; previous attempts also returned 502/504 capacity errors.
- Bagmati, Gandaki, Lumbini, Karnali, and Sudurpashchim data are therefore not cached yet.

## Latest Git commit

`026a441` — Implement administrative, hotel, transport, peaks and Wikidata preprocessing pipelines with validation tests

## Pending tasks

- Resume Bagmati, then Gandaki, then the remaining provinces when an Overpass endpoint is available.
- Run the cleaner to produce `attractions_nepal_clean.csv` and `shortlist_candidates.csv`.
- Run the completed-data report and full test suite after installing project test dependencies.
- Commit and push the completed work to the configured GitHub remote.

Registry readiness currently remains research-grade rather than production-ready: all 30 records have planning-duration estimates, but all coordinates, access rules, fees and operating hours still require entrance-level evidence; none are itinerary-ready.

## Exact next development step

Run `python -m unittest discover -s tests -p 'test*.py'` after installing the missing `numpy` dependency, then resume `fetch_attractions_nepal_filtered.py --split` only with an available Overpass endpoint; otherwise continue official-source curation for Kathmandu Valley and Pokhara.
