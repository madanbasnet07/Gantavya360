# REST API Contract

Phase 10: guest `POST /api/v1/recommendations/` is implemented; see [Recommendation API](RECOMMENDATION_API.md). Other proposed write endpoints remain deferred.

Phase 9 public catalog endpoints are implemented with trailing slashes. See [Core API implementation](CORE_API_IMPLEMENTATION.md) for authoritative implemented routes, filters and responses. Planning, authentication and admin REST endpoints below remain proposed.

Base path: `/api/v1`. JSON responses include `retrieval_status`, `verification_quality`, and `environment` whenever data is dynamic or sourced.

## Public endpoints

| Method | Path | Purpose |
|---|---|---|
| GET | `/provinces`, `/districts`, `/local-units` | Administrative filters |
| GET | `/destinations` | Search/filter destinations |
| GET | `/destinations/{id}` | Destination details and supported evidence |
| GET | `/attractions` | Curated attraction search |
| GET | `/attractions/{id}` | Fees, hours, access and sources |
| POST | `/recommendations` | Guest or authenticated recommendation request |
| POST | `/trips/preview` | Generate an unsaved itinerary and budget |
| GET | `/transport/routes` | Static or cached route options |

## Authenticated endpoints

| Method | Path | Purpose |
|---|---|---|
| POST | `/auth/register`, `/auth/login`, `/auth/logout` | Account lifecycle |
| GET/PATCH | `/me`, `/me/preferences` | Profile and preferences |
| GET/POST | `/trips` | List or save trips |
| GET/PATCH/DELETE | `/trips/{id}` | Manage owned trip |
| POST | `/trips/{id}/regenerate` | Re-run constrained itinerary generation |
| GET/POST/DELETE | `/favourites` | Manage favourite destinations |
| GET | `/recommendations/history` | User recommendation history |

## Admin endpoints

`/admin/sources`, `/admin/observations`, `/admin/attractions`, `/admin/providers`, and `/admin/cache` require staff permissions and support review/audit operations.

## Example planning request

```json
{
  "region": "Kathmandu Valley",
  "start_date": "2027-01-10",
  "end_date": "2027-01-12",
  "travellers": 2,
  "budget_npr": 30000,
  "must_visit_attraction_ids": ["KV001"],
  "pace": "moderate",
  "transport_mode": "mixed"
}
```

Responses include itinerary days, activities, budget items, assumptions and a `data_quality` object. Validation errors use DRF's field-error shape; provider failures return fallback status rather than fabricated values.
