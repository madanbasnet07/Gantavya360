# Step 45: Wikidata attraction preprocessing

Audit date: December 5, 2026. Structural cleaning is complete; full geographical
and individual attraction verification remains pending.

Run from the repository root:

```powershell
.\.venv\Scripts\python.exe machine_learning/preprocess_wikidata.py
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

Input: `datasets/raw/nepal_tourist_attractions_wikidata_raw.csv.csv`.
The double extension is preserved to keep the original file immutable.
Output directory: `datasets/processed/wikidata` (Git-ignored).

| Output | Records | Meaning |
| --- | ---: | --- |
| attractions_all.csv | 311 | One record per Wikidata entity |
| attractions_candidate.csv | 287 | Passed local structural screening; unverified |
| attractions_review_required.csv | 23 | Multiple distinct source coordinates |
| attractions_excluded.csv | 1 | Temple collection, not one Nepal attraction |
| source_records.json | 334 | Original values with CSV record numbers |

`validation_report.json` records raw-file SHA-256, counts, issues and limitations.
There were no malformed or globally out-of-range coordinate values in this input.
The 23 repeated entity IDs all contain different coordinates. These variants are
retained as JSON arrays; their canonical latitude/longitude fields remain blank.
No coordinate is selected by row order or averaged. Exact numerical coordinate
duplicates can consolidate, but genuinely differing values require review.

WKT coordinates are longitude first. Unicode names are normalized to NFC and
whitespace is cleaned, while raw values remain available. Categories and website
URLs are preserved as arrays. Distinct IDs with the same normalized name are
flagged rather than merged. Website syntax checks do not establish reachability
or official ownership. No website content is fetched by the script.

## Scope and evidence

[Q2642068](https://www.wikidata.org/w/index.php?title=Q2642068&oldid=2311382014)
describes a collection of 108 temples, has both India and Nepal country statements,
and has a coordinate outside the broad Nepal screening bounds. It is excluded
from single-attraction candidates, not described as an entirely foreign collection.
This example demonstrates why a Nepal country statement alone is insufficient.

The screening rectangle (latitude 26–31, longitude 80–89) is deliberately broad.
It cannot establish Nepal membership or remove every foreign entry. Border peaks,
ranges and other non-point entities need further review. No province, district,
accessibility or itinerary suitability is inferred from the rectangle.
Bulk Wikidata API access failed DNS resolution during this run. Individual pages
were inspected through web access, but there was no full entity-country audit.
For example, Kubi Gangri's source page describes Nepal/China and differing
coordinates; its duplicate-coordinate group remains in review.

Every output row is `unverified`, country validation is `pending`, and
`itinerary_ready` is false. No records are promoted to `datasets/curated`.
The original export query and collection timestamp were not supplied.

[Wikidata licensing](https://www.wikidata.org/wiki/Wikidata:Licensing) confirms CC0
for structured data (checked December 5, 2026). This does not cover arbitrary
content on external linked websites. The project owner also reports permission
to reuse needed official data; that statement does not verify individual facts.

Remaining work: country/boundary and entity-scope review, resolution of coordinate
conflicts, possible cross-ID duplicates (for example Jakhera Lake/Jakhera Tal),
and verified fees, opening hours and visit durations for itinerary curation.
The next planned dataset task is Step 46: Himalayan peaks.
