# Project Status

Updated: 2026-12-06

## Completed tasks

- Hardened the OSM attraction collector with verified province relation IDs, retries/backoff, delays, User-Agent, JSON validation, caching, split queries, and OSM attribution.
- Verified all seven province relations, including OSM's `Bagamati Province` spelling.
- Reused cached Koshi and Madhesh results; no successful downloads were repeated.
- Added the offline cleaning/shortlisting pipeline and OSM-specific tests.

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

Final nationwide CSVs are not present yet.

## Test results

- `python -m unittest tests.test_osm_attractions`: **11 passed**.
- Full discovery is currently blocked by missing optional `numpy` for `test_recommender.py` and `test_saved_model.py`.

## Current blockers

- Public Overpass endpoint DNS/network failure occurred while prioritizing Bagmati; previous attempts also returned 502/504 capacity errors.
- Bagmati, Gandaki, Lumbini, Karnali, and Sudurpashchim data are therefore not cached yet.

## Latest Git commit

`9708795` — Combine trekking datasets and evaluate regression models using grouped cross-validation

## Pending tasks

- Resume Bagmati, then Gandaki, then the remaining provinces when an Overpass endpoint is available.
- Run the cleaner to produce `attractions_nepal_clean.csv` and `shortlist_candidates.csv`.
- Run the completed-data report and full test suite after installing project test dependencies.
- Commit and push the completed work to the configured GitHub remote.

## Exact next development step

Run `python -u fetch_attractions_nepal_filtered.py --split --endpoint <working-overpass-endpoint>` and confirm Bagmati cache creation before continuing province by province.
