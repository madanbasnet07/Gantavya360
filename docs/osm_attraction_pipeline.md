# OSM attraction collection, cleaning and shortlist

Run from the repository root using Python 3 and requests:

```powershell
.\.venv\Scripts\python.exe -u fetch_attractions_nepal_filtered.py
.\.venv\Scripts\python.exe clean_attractions_nepal.py
.\.venv\Scripts\python.exe -m unittest discover -s tests -q
```

The first command needs network access. The second is offline and uses only the
standard library. Output CSVs use UTF-8 with BOM for Windows compatibility.

## Collector fixes

The original script was run before modification. Initial attempts encountered DNS
restriction, primary-server HTTP 502 capacity errors, and an HTML runtime error
with HTTP 200 from Kumi/Private.coffee. The VK public instance successfully returned
all seven province boundaries. Its live English names were Koshi Province, Madhesh
Province, **Bagamati Province**, Gandaki Province, Lumbini Province, Karnali Province
and Sudurpashchim Province. The original `Bagmati` regex does not match Bagamati.

The collector now validates province relation IDs, admin levels and ISO3166-2 codes
before querying province areas. This avoids dependence on English spelling.
References: [OSM province register](https://wiki.openstreetmap.org/wiki/Nepal/Boundaries/Provinces)
and [public Overpass instances](https://wiki.openstreetmap.org/wiki/Overpass_API).

Requests are sequential with a User-Agent, 15-second delay, connection/read
timeouts, exponential retry backoff and Retry-After handling. Non-JSON responses
and runtime remarks are rejected. Matching successful responses are cached under
`datasets/raw/osm_overpass`; reruns resume without re-querying completed provinces.
Use `--refresh` only when a fresh snapshot is needed, or `--endpoint URL` to prefer
a suitable public interpreter. Use `--split` to query each tag family separately
for uncached provinces when whole-province queries time out; successful chunks
are also cached. Retries reduce whole-query timeout reservations from 240 to 120
and then 60 seconds, without accepting partial results. The Kumi endpoint was replaced by its documented
Private.coffee successor and a documented VK fallback was added.

No final CSV is published if any province fails or returns no elements. Province
response counts, server URLs, collection dates and source timestamps are stored
in `osm_collection_manifest.json` after a successful full run. Never mistake a
partial download for national coverage. Cached provinces can have different
snapshot times, which the manifest makes explicit.

Tag filters are anchored to exact categories. Categories come only from matching
tags, so a place with tourism=hotel and historic=monument is classified as the
monument that matched the query. Source natural-feature restrictions and hub
bounding boxes are retained. This remains a filtered inventory, not all OSM
attractions: named natural features need Wikidata or website metadata even in hubs.

English `name:en` is preferred. Otherwise a Latin-script OSM name is retained as a
fallback label, not certified English. No translation is invented. Non-Latin-only
names leave `name` blank for manual translation. `name_ne` is populated only from
the explicit name:ne tag; original name tags remain in cached responses. Website
falls back to contact:website when needed.

## Cleaning and ranking

`attractions_nepal_clean.csv` preserves every original column in the original
order. Manual verification columns remain blank. Names are Unicode/whitespace
normalized; missing/nonfinite coordinates and points outside latitude 26.3–30.5,
longitude 80.0–88.3 are rejected. This rectangle is a requested screening rule,
not a precise Nepal border test.

Duplicates have the same case-insensitive normalized name (or the preserved
local name when English is absent) within 200 metres, measured with haversine
distance. The highest-ranked existing row is retained; source tags are not
merged into an invented composite. Comparisons are against retained representatives,
avoiding long transitive chains. Removed IDs, retained IDs, distance and category/
Wikidata conflicts are logged in `osm_attractions_report.json`. Review generic
names because separate nearby temples/viewpoints can share a name.

`shortlist_candidates.csv` has the same columns plus `reason`. Each hub gets up
to 40 rows, sorted by descending priority, then number of populated Wikidata,
website and opening-hours fields. Remaining ties prefer Wikidata, website, hours,
then name and OSM ID for determinism. No rows are invented if a hub has fewer than
40. Ranking reflects source metadata, not popularity, safety or operational
verification. OSM fee tags remain verbatim; they are not converted to amounts.

The JSON and text reports contain raw and cleaned totals, province/hub/category
counts, field completeness, coordinate rejections and duplicate decisions.
All generated data is attributed as **(c) OpenStreetMap contributors (ODbL)**,
with the attribution also in `OSM_ATTRIBUTION.txt`. Preserve it when sharing.
Do not use way/relation centers as verified visitor entrances. Manually confirm
access, precise coordinates, fees, opening hours and visit duration before planning.
