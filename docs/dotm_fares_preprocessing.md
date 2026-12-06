# Step 48: DoTM passenger bus fares

Audit date: December 5, 2026.

```powershell
.\.venv\Scripts\python.exe machine_learning/preprocess_dotm_fares.py
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

Inputs remain unchanged:

- `datasets/raw/nepal_passenger_bus_fares_dotm_raw.csv`
- `datasets/raw/dotm_passenger_bus_metadata.json`

Outputs are Git-ignored under `datasets/processed/transport`:

| File | Records |
| --- | ---: |
| dotm_fares_all.csv | 280 |
| dotm_fares_candidates.csv | 279 |
| dotm_fares_review.csv | 1 |

`dotm_validation_report.json` includes both input SHA-256 hashes, original
collection metadata, counts, detected issues and limitations. Each CSV row retains
all original field values in `raw_record_json` and its source record number.

## Parsing and validation

Distances are converted to kilometres and previous, normal, deluxe and super-deluxe
fares to numeric NPR values. Decimal arithmetic avoids binary rounding during
parsing and comparisons. Currency interpretation is supported by the supplied
metadata's explicit NPR value, not the `Rs.` symbol alone. Malformed amounts,
nonpositive values, missing columns, duplicate IDs and mismatched metadata are
not silently accepted. The raw values are never overwritten.

All 280 distances and fare columns parse successfully. All fare tiers satisfy
normal <= deluxe <= super deluxe. Previous fares may exceed normal fares; a fare
reduction is not treated as an error. No fixed premium percentage is assumed.

There are 44 normalized origins and 125 normalized destinations. The initial 126
distinct destination strings include `Katari` and `katari`; case-insensitive lookup
keys unify those spellings while display names and raw records remain preserved.
No geographical aliases, district/province mappings or locations are inferred.

Five endpoint pairs occur twice: Kathmandu–Biratnagar, Kathmandu–Morang,
Nepalgunj–Salli Bazaar, Nepalgunj–Pokhara and Bardivas–Charikot. Their route details
differ, so all records remain distinct. Endpoint pairs are not sufficient keys.

Route ID 201 has `Birgunj-Gaighat` in the origin, destination and route-detail
fields (222 km; normal fare NPR 807). This is flagged for source review. The
script does not split the text or guess corrected endpoints.

## Provenance and use limits

The supplied collector metadata identifies the Department of Transport Management,
[source fare page](https://dotm.gov.np/pages/find-rental-rates/), Passenger Bus
category, three collected pages and collection timestamp
`2026-12-05T05:19:18.058090+00:00`. This verifies consistency with the local
collection record, not independently with the live publication. The original
`independent_total_verified: false` value is retained.

Live source retrieval failed during this audit. Fare effective date remains
blank; collection time must not substitute for it. No current-fare verification,
per-passenger billing rule, reverse-direction applicability, travel duration,
operator availability or additional-charge policy is invented. Every row remains
unverified with `budget_ready` false. Structurally clean candidates can support
further transport-data review, but are not presented as current ticket quotes.

The project owner reports reuse permission for needed official data. This is
recorded as owner-reported permission, separately from independent licence evidence.
Nothing is uploaded or promoted to `datasets/curated`.

Next: Step 49, curate at least 30 individually verified attractions across
Kathmandu Valley and Pokhara. Later cost and opening-hour collection must include
evidence dates and explicit per-person/shared cost units.
