# Step 44: Administrative preprocessing

Audit date: December 5, 2026.

Run from the repository root in PowerShell:

```powershell
.\.venv\Scripts\python.exe machine_learning/preprocess_administrative.py
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

The script reads the three existing `datasets/raw/all-*.json` files without modifying them.
Outputs are local, Git-ignored CSV files under `datasets/processed/administrative`:
`provinces.csv`, `districts.csv`, `local_units_all.csv`,
`local_units_candidates.csv`, and `local_units_review.csv`.
`validation_report.json` records input SHA-256 hashes, counts, issues and limitations.

## Count reconciliation

The source contains 7 provinces, 77 districts and 775 local-unit-level records.
Source local-unit IDs with the seventh character 1–4 yield 753 candidates;
22 records with character 5 are retained separately for review. These include
Koshi Tappu, Langtang, Khaptad and Lumbini Sanskritik. Do not describe all 22 as
confirmed parks, deduplicate by name, or treat the code partition as an official
classification. Source type codes are preserved without invented type labels.

The [MoFAGA provincial count table, page 10](https://www.mofaga.gov.np/download-notice-file/Notices-20240714205810778.pdf#page=10)
lists 753 local governments: 6 metropolitan, 11 sub-metropolitan, 276 municipal
and 460 rural municipal governments. The indexed official table was accessible;
direct PDF retrieval failed during this audit. Its provincial totals are:

| Province | Expected local governments |
| --- | ---: |
| Koshi | 137 |
| Madhesh | 136 |
| Bagmati | 119 |
| Gandaki | 85 |
| Lumbini | 109 |
| Karnali | 79 |
| Sudurpashchim | 88 |

The raw province records identify Open Admin Data as their source. Its
[local-unit directory](https://openadmindata.org/np/local_units/) describes 775
local-unit-level divisions. District and local-unit records have empty source
objects; no missing row URLs, collection dates or licences are invented.

## Validation and remaining limitations

IDs, levels, source-code consistency, parent references and ancestor chains are
checked before export. Duplicate IDs or invalid hierarchy stop processing.
Coordinates are converted to numbers; invalid values remain blank and retain
their raw strings. A broad Nepal bounding box flags obvious anomalies, but is
not a boundary or centroid verification. Missing sources are flagged.
English names are whitespace-normalized; province alias `Sudur Paschim` becomes
`Sudurpashchim` for compatibility with the recommender, with the original retained.

Every row remains `unverified`. Matching aggregate counts does not establish that
all names, IDs, types, coordinates or district assignments are officially correct.
The NP identifiers are source identifiers, not certified government codes.
Reuse conditions remain unconfirmed. No outputs are promoted to `datasets/curated`.

Before production import, reconcile each candidate against an official local-level
directory, classify the 22 review records individually, and retain licence evidence.
The next planned preprocessing task is Step 45: Wikidata attractions.
