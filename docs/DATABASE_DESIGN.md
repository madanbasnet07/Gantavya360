# Database Design

PostgreSQL/Supabase is the system of record. Existing identifiers remain in `external_id` fields and are never regenerated during imports.

## Core tables

| Table | Key fields and constraints |
|---|---|
| `user` | Django user UUID/int PK, email unique, role (`GUEST` is session-only, `USER`, `ADMIN`), timestamps |
| `user_preference` | user FK unique, budget, pace, interests JSON, dietary/accessibility preferences |
| `province` | `code` unique, name |
| `district` | province FK, `code` unique, name |
| `local_unit` | district FK, `code` unique, name |
| `destination` | preserved source ID unique, name, region, category, nullable geo point, province/district/local-unit FKs, interest scores, evidence FK/status |
| `attraction` | preserved `attraction_id` unique, name/category, planning region, nullable destination FK, nullable geo point, registry status |
| `admission_fee` | attraction FK, nationality/visitor class, amount `numeric(12,2)`, currency, basis, valid dates, source observation FK, verification quality |
| `opening_hour` | attraction FK, weekday, opens/closes, closed flag, seasonal dates, source observation FK |
| `access_rule` | attraction FK, rule type/text, applies-to, source observation FK, verification quality |
| `transport_route` | source/destination locality, mode/class, distance, duration, fare numeric, per-person/per-vehicle basis, effective/observed dates, status |
| `trip` | owner nullable FK, guest session token hash nullable, title, dates, region, travellers, budget, status, timestamps; check owner XOR guest session |
| `trip_attraction` | trip+attraction unique, must_visit, priority, notes |
| `itinerary_day` | trip FK, day number unique per trip, date, notes |
| `itinerary_activity` | day FK, optional attraction FK, sequence, type, start/end, travel minutes, status |
| `budget_item` | trip FK, category, description, quantity, unit amount/currency, total, basis, status/source |
| `accommodation_option` | provider/external ID, name, region, geo, room type, occupancy, price, currency, tax/breakfast flags, booking URL, retrieval/verification/environment statuses |
| `transport_option` | trip FK nullable, route/mode, provider/external ID, fare/duration, link, statuses |
| `recommendation_request` | user nullable, session, preferences snapshot, model version, created timestamp |
| `recommendation_item` | request FK, destination FK, rank, score, explanation |
| `favourite` | user FK + destination FK unique, created timestamp |
| `data_source` | publisher, URL, licence, version/snapshot, collection method, reuse restrictions |
| `data_observation` | source FK, entity type/ID, observed fields JSON, observed date, verification quality, notes |
| `api_provider` | provider code unique, purpose, base URL, auth env var, enabled flag |
| `api_cache` | provider FK, request hash unique, request metadata, response JSON, retrieved/expiry timestamps, retrieval status, environment |

## Constraints and indexes

- Use `numeric(12,2)` for money and explicit ISO currency codes; reject negative amounts.
- Latitude/longitude are nullable until verified and constrained to valid geographic ranges.
- Unique source IDs, attraction IDs, destination IDs and provider external IDs within provider scope.
- Index region/category, destination planning region, attraction geo/status, trip owner/status, observation entity, cache provider/expiry.
- Use `CheckConstraint` for statuses, occupancy > 0, dates and itinerary day/sequence ordering.
- Do not create a destination–attraction FK unless geographical identity and evidence support the mapping; retain `mapping_status` and notes for unresolved cases.

## Guest persistence

Guest trips use a signed, expiring session token and are not placed in a user's history. Registration can claim a guest trip by presenting the token; only then is `trip.owner_id` populated.
