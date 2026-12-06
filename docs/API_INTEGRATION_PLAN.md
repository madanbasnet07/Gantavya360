# API Integration Plan

Recorded from manual tests performed in the normal VS Code environment on **2026-12-06**. No external API calls were repeated in the restricted Codex environment, and no integrations are implemented yet.

## Provider feasibility

| Provider | Intended use | Endpoint / auth | Manual result | Status and limitation |
|---|---|---|---|---|
| Open-Meteo | Weather forecasts | Open-Meteo forecast API; no key reported | HTTP 200; Kathmandu weather retrieved | Candidate live provider; cache forecast responses and fall back to `CACHED`/`UNAVAILABLE` |
| OpenRouteService / HeiGIT | Driving, walking, matrix routing | New HeiGIT API endpoint; `ORS_API_KEY` | Driving HTTP 200, walking HTTP 200, matrix HTTP 200; Kathmandu–Pokhara 196.84 km | Key required; cache routes/matrices and label estimates by routing mode/date |
| Nuitée LiteAPI | Hotel search and domestic flights | `LITEAPI_KEY`; sandbox credentials | Kathmandu/Pokhara searches passed; 40 hotel listings, 33 monetary rates; four Nepal domestic flight routes passed | Production authorization, pricing and external-booking permission unresolved; do not expose sandbox data as live production data |
| ExchangeRate-API | Currency conversion | `https://open.er-api.com/v6/latest/USD`; no key | HTTP 200; USD→NPR retrieved | Cache rates with retrieval timestamp; mark stale rates `CACHED` |
| Nepgram | Optional tours/accommodation/events | Provider endpoints; auth/reuse terms unresolved | 63 tour packages, 8 accommodation listings, 1 event; transport/rental/popular-place endpoints HTTP 404 | Optional only; confirm reuse permission before implementation |
| Nepal Rastra Bank | Official exchange/reference data | API request | Timed out | Defer integration; retain ExchangeRate-API fallback |
| Leaflet + OpenStreetMap | Interactive maps | Frontend map tiles/data | Selected; frontend testing pending | Respect tile attribution and usage policy |

## Local transportation policy

Use the retained DoTM fare datasets for government fares, documented distance-based estimates for local buses/taxis/private vehicles/boats, and external booking links where available. Never claim live taxi pricing without authorized data access. Distinguish per-person, per-vehicle and shared costs.

## Status vocabulary

Every external-data field must carry one of: `LIVE`, `CACHED`, `VERIFIED`, `ESTIMATED`, or `UNAVAILABLE`, plus `source_url`, `retrieved_at`/`observed_on`, and (where relevant) expiry or fare-effective date.

## Caching and fallback rules

1. Cache successful responses keyed by provider, endpoint, normalized parameters and retrieval date.
2. Return fresh live data when authorized and available.
3. On timeout, quota, authorization or provider failure, use an unexpired cached response and label it `CACHED`.
4. If no cache exists, use only documented local estimates/verified static records and label them `ESTIMATED` or `VERIFIED`.
5. Otherwise return `UNAVAILABLE`; never fabricate a price, route, forecast or availability.
6. Keep credentials server-side and out of logs, datasets and client bundles.

## Next phase

Select API contracts, design Django models and service boundaries, then implement provider adapters behind a common status-aware interface. Production authorization and commercial reuse terms must be resolved before enabling LiteAPI booking or live-rate claims.
