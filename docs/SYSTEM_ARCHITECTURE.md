# Gantavya360 System Architecture

## Architectural style

Gantavya360 uses a modular Django monolith with a React/Vite single-page client. PostgreSQL is hosted through Supabase. The existing scikit-learn hybrid recommender remains a Python service module loaded by Django; itinerary generation and budget estimation are deterministic application services. External providers are adapters behind provider-neutral interfaces.

```text
React + Vite + Tailwind + Leaflet
              | HTTPS/JSON
        Django REST Framework
  auth | catalog | planner | budget | recommendations | integrations
              |
 PostgreSQL/Supabase  +  cache table
              |
 static datasets/models | provider adapters (live/cached)
```

## Runtime modules

- `accounts`: registration, login, profile, preferences and roles.
- `catalog`: provinces, districts, local units, destinations and curated attractions.
- `evidence`: sources, observations, verification quality and status history.
- `recommendations`: feature preparation, model inference and recommendation history.
- `planner`: guest/session plans, saved trips, constraints and itinerary generation.
- `budget`: rule-based cost calculation and explicit assumptions.
- `integrations`: provider-neutral clients, cache lookup, fallback and status metadata.
- `transport`: static DoTM fares and future route/flight adapters.

## Roles and access

- Guest: browse public catalog, request recommendations and generate an unsaved itinerary in a signed session.
- Registered User: all guest capabilities plus saved trips, favourites, preferences and recommendation history.
- Admin: Django staff permissions for curated data, evidence review, provider configuration and audit logs.

Authentication uses Django REST Framework token or HttpOnly cookie sessions. Passwords are Django-hashed; role checks are server-side. Supabase is the PostgreSQL provider, not a replacement for application authorization.

## Data-state model

`retrieval_status` describes freshness (`LIVE`, `CACHED`, `UNAVAILABLE`). `verification_quality` describes evidence (`VERIFIED`, `ESTIMATED`, `UNAVAILABLE`). `environment` is separate (`SANDBOX` or `PRODUCTION`). A sandbox monetary result can never be presented as a production offer.

## Security and reliability

- Keep API keys server-side in environment variables; redact them from logs.
- Validate ownership on every trip/favourite/history query.
- Rate-limit anonymous planning and provider calls.
- Cache provider responses by normalized request hash and expiry.
- Use timeouts, retries with bounded backoff, and circuit breaking per provider.
- Store provider payloads and terms metadata for auditability, not credentials.
- Apply Leaflet/OpenStreetMap attribution and provider-specific usage limits.

See the ERD, endpoint contract and implementation roadmap for build order.
