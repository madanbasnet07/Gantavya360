# Step 46: Himalayan peaks preprocessing

Audit date: December 5, 2026.

```powershell
.\.venv\Scripts\python.exe machine_learning/preprocess_peaks.py
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

Input: `datasets/raw/nepal_himalayan_peaks_raw.csv` (unchanged).
Outputs: Git-ignored `datasets/processed/peaks/peaks_all.csv`,
`peaks_candidate.csv`, `peaks_review_required.csv`, `peaks_excluded.csv`,
and `validation_report.json`.

## Results

480 unique peak identifiers; no duplicate names or IDs in the input.
All 480 records are preserved, including all 29 original columns in each row's
`raw_record_json`. Source record numbers and a SHA-256 fingerprint permit tracing
each normalized record back to the original export.

| Output status | Records |
| --- | ---: |
| Candidate | 466 |
| Review required | 9 |
| Excluded from Nepal discovery | 5 |

Source host classifications indicate 307 Nepal-only peaks, 168 shared-border
peaks and five peaks outside Nepal. Foreign exclusions are CTSE (Changtse),
KABD (Kabru Dome), OMBK (Ombak Himal), PLNG (Palung) and GAN7 (Ganesh VII).
Shared-border peaks are retained; their classification does not establish access
from Nepal or any particular climbing route.

Review findings overlap: five trekking flags lack a valid trekking year; three
false trekking flags have historical year values; HIMJ has the suspicious year
`20`; SANK (Sano Kailash) lacks a location. Historical flag/year combinations
are review prompts, not proof of erroneous data. The year `20` is not guessed
as 2002 or another year. Heights span 5,407–8,849 metres and every feet/metres
pair agrees within 0.5 feet. No height correction was needed.

## Normalization and limits

The script trims whitespace, preserves Unicode, parses finite positive heights,
checks height conversion within a five-foot tolerance, validates boolean values,
and accepts optional year values from 1800 through the execution year's current
UTC year. `NA`, `N/A`, `NaN` and `null` markers become missing normalized values;
original strings remain in `raw_record_json`. It rejects duplicate normalized IDs
and flags malformed IDs, inconsistent host labels and inconsistent region labels.

`REGION` describes mountain regions, not Nepal's administrative provinces.
No coordinates are supplied. No province/district assignments or coordinates
are invented. All records remain unverified and not ready for itinerary use.
`OPEN`, `UNLISTED`, `TREKKING`, climbing status and restrictions describe the
source snapshot; they do not establish current permits, access, or safety.
Memo values and partial ascent dates remain raw, without invented prose or dates.

The [Himalayan Database guide, Appendix B](https://www.himalayandatabase.org/downloads/Himalayan%20Database%20Guide.pdf#page=60)
describes the matching PEAKS schema. Indexed guide text was consulted; direct PDF
retrieval failed during this audit. The [publisher's online database](https://www.himalayandatabase.com/online.html)
also documents peak identifiers and search facilities. Schema correspondence
does not establish the exact source download, collection date or snapshot version
of this local CSV. Those provenance details remain pending.

The owner reports reuse permission for needed official data. Applicability to
this particular Himalayan Database-derived export is not independently confirmed;
no blanket CC0 or government-data licence is assigned to it.

No protected datasets are tracked or uploaded, and no records are promoted to
`datasets/curated`. Next planned dataset task: Step 47, both hotel datasets.
