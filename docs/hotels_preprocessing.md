# Step 47: Hotel dataset preprocessing

Audit date: December 5, 2026.

```powershell
.\.venv\Scripts\python.exe machine_learning/preprocess_hotels.py
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

Inputs, preserved without modification:

- `datasets/raw/nepal_hotel_bookings_huggingface_raw.csv`: 379 rows.
- `datasets/raw/nepal_hotels_huggingface_raw.csv`: 729 rows.

Outputs live in Git-ignored `datasets/processed/hotels`. For each source,
`bookings_all.csv` / `catalog_all.csv` contain every record; matching
`_candidate`, `_review_required` and `_excluded` files partition those records.
Every row contains its exact source fields in `raw_record_json` and a source
record number. IDs are file-row identifiers, not stable global hotel IDs.
`validation_report.json` records source hashes, counts and limitations.

| Dataset | Candidates | Review | Excluded |
| --- | ---: | ---: | ---: |
| Booking export | 379 | 0 | 0 |
| Hotel information | 701 | 17 | 11 |

Candidate means structurally parsed, not verified, currently available or
budget-ready. All rows remain unverified and `budget_ready` is false.

## Prices and booking context

All booking price strings explicitly state NPR. Original and discounted/current
prices are parsed separately and cross-checked; all current values agree with
the main price field. Taxes are classified separately: 372 included, four with
an explicit extra amount, two unspecified additional charges, one unknown.
Additional taxes are not blindly added to a price with unknown billing basis.

All 379 URLs contain search dates October 8–10, 2024, two adults, zero children
and one room. This provides two-night search context, not proof that the displayed
amount is per stay, per room, per night or per person. No nightly rate is derived.
These are historical search parameters, not a known collection timestamp.
Canonical property URLs omit query strings and fragments; the original URL remains
in the private raw record. There are 379 distinct canonical property paths.

The `Occupancy` field actually holds availability messages such as rooms remaining.
It is preserved as `availability_message`, never converted into room capacity.
Booking ratings are kept on their source scale, which has not been confirmed;
they are not equated with the catalog's explicitly labelled five-point ratings.
Distances are converted from metres/kilometres to kilometres, but their downtown
reference point is unspecified.

The catalog contains 130 dollar-marked prices, 40 pound-marked prices and 559
missing prices. Numeric amounts and symbols are separated; symbols alone do not
certify USD or GBP. No currency conversion, missing-price imputation or current
nightly-price assumption is made. All rate bases remain unknown.

## Locations, categories and identity

Catalog coordinates are numeric and pass global ranges and a broad Nepal rectangle;
this is not point-in-country or hotel-location verification. Booking records lack
city/coordinates, and neither is copied from an unverified identity match.
City normalization handles only narrow spelling/case aliases (`Pokhara municipality`
to `Pokhara`, `begnastal` to `Begnastal`). Lekhnath and Pokharaleknath are preserved;
no administrative district/province mapping is invented. Phone values stay text.

Eleven records classified as non-accommodation businesses are excluded based on
source categories. Seventeen records need review: 13 share normalized names with
other catalog records, two lack a city, and two have uncertain categories.
Namesakes are preserved, not deduplicated by name.

`identity_overlap_review.csv` contains 134 proposed pairs: 120 exact normalized-name
pairs and 14 pairs with SequenceMatcher name similarity of at least 0.90. These
are pair counts, not a count of confirmed distinct hotels. Matching retains
meaningful words such as Hotel and does not transliterate names. The score is a
text similarity measure, not a probability. No records are merged automatically.
Manual confirmation should use addresses, coordinates, official property links
or phone numbers before joining prices and locations. The method can miss aliases
and can propose false matches; it is a review aid only.

## Provenance and next steps

Filenames identify Hugging Face, but original repository URLs, dataset versions,
collection dates and licence evidence were not supplied. The owner reports reuse
permission for needed official data; applicability to these third-party hotel
exports remains unconfirmed. No datasets are uploaded or promoted to curated data.

Before budget integration: confirm property identity, location, currency code,
price date and room/night/person basis, taxes, room capacity and availability.
Next planned dataset task: Step 48, DoTM passenger bus fare preprocessing.
