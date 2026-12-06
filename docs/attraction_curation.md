# Step 49: Initial attraction registry

Reviewed December 5, 2026. Identity and planning-region curation is complete for
30 attractions, with 15 in Kathmandu Valley and 15 in the Pokhara area.
This is not full operational verification: zero records are itinerary-ready.

Canonical data: `datasets/curated/attractions_registry.json`.
Readable export: `datasets/curated/attractions_registry.csv`.
Validation report: `datasets/processed/curation/attractions_validation_report.json`.

```powershell
.\.venv\Scripts\python.exe scripts/validate_attraction_registry.py
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

Edit the canonical JSON for future evidence updates, then regenerate the CSV.
The JSON includes a source register with publisher, page URL, title, evidence
locator, check date and access method. Each attraction links its reviewed claims
to a source and explicitly limits verification to name and planning region.
Category labels are our application taxonomy, not official administrative codes.
The check date records source consultation, not a visit or a publication date.

## Selected attractions

| Kathmandu Valley | Pokhara area |
| --- | --- |
| Kathmandu Durbar Square | Phewa Lake |
| Patan Durbar Square | Begnas Lake |
| Bhaktapur Durbar Square | Rupa Lake |
| Swayambhunath Stupa | Sarangkot |
| Boudhanath Stupa | World Peace Pagoda |
| Pashupatinath Temple precinct | Pumdikot Mahadev statue |
| Changu Narayan Temple complex | Davis Falls |
| Budhanilkantha Temple | Gupteshwor Mahadev Cave |
| Garden of Dreams | Mahendra Cave |
| Narayanhiti Palace Museum | Bat Cave |
| National Museum of Nepal | Bindhyabasini Temple |
| Patan Museum | International Mountain Museum |
| Hiranya Varna Mahavihar (Golden Temple) | Gurkha Memorial Museum |
| Central Zoo | Tal Barahi Temple |
| National Botanical Garden, Godawari | Seti River Gorge at Mahendra Pul |

## Evidence and boundaries

The seven Kathmandu Valley monument zones are supported by
[UNESCO](https://whc.unesco.org/en/list/121). Additional identities and region
associations were checked through Nepal Tourism Board, Pokhara Metropolitan City,
and operator/government pages. For example, the
[Pokhara inventory](https://tourism.pokharamun.gov.np/packages/cluster) distinguishes
the three caves, and the [botanical garden factsheet](https://www.nbg.gov.np/pages/factsheet/)
locates that garden in Godawari, Lalitpur. All individual source URLs are in the registry.

Planning regions are broad product areas, not verified municipal boundaries.
Lake extents and viewpoint areas are not routing points. No coordinates are copied
from unverified Wikidata rows or guessed from names. Entrance coordinates,
opening schedules, entry fees, visit durations and access restrictions remain null.
No null value means free entry, zero duration or unrestricted opening.

The registry does not overwrite, merge or relabel previous raw/processed records.
It uses stable project IDs (KV001–KV015 and PK001–PK015). Future crosswalks to
Wikidata and administrative identifiers need separate identity checks.
Only short original factual notes are stored, not copied promotional descriptions,
photos or full website pages. Owner-reported official-data reuse permission does
not imply unrestricted reuse of every linked website's text or media.

## Explicit follow-up issues

- Patan Durbar Square and Patan Museum share a visit group. Resolve ticket bundles
  and time overlap before scheduling both; two registry entries do not imply two
  independent admission charges.
- Central Zoo has conflicting hours on the
  [NTNC project page](https://www.ntnc.org.np/project/central-zoo) and
  [zoo contact page](https://centralzoo.org.np/contact-us/). Keep the conflict open.
- Gurkha Museum is listed in ward 16 in the municipal inventory, while
  [NTB's museum page](https://ntb.gov.np/en/museum-tour-in-pokhara) describes Pardi.
  Identity and broad Pokhara location are supported; its exact visitor entrance
  needs operator confirmation.
- Pashupatinath requires precinct-specific access eligibility checks.
- Tal Barahi needs separately verified boat transfer conditions and costs.
- The botanical garden supplies extent coordinates, not an entrance point.
- The Seti entry is specifically the Mahendra Pul viewing location; do not route
  to an arbitrary point on the entire gorge.

## Validation and next work

Validation checks unique IDs/names, evidence references, region coverage, related
attraction references, coordinate pairs and premature readiness flags. It cannot
prove the truth of a source or replace manual review. The first export has 30
records, 15 source references (including follow-up sources), one explicit hours
conflict and zero itinerary-ready records.

Step 50: collect fees by visitor category, dated opening schedules/closures,
visit-duration estimates with their basis, and access restrictions. Entrance-point
verification also remains a prerequisite for the later routing/planning engine.
Useful sources already found include the NTB fee table, the International Mountain
Museum visitor page and individual operator pages. Reconcile conflicting pages
before assigning verified operational values.
