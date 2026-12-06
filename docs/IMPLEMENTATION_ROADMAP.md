# Implementation Roadmap

1. **Architecture foundation** — create Django project/apps, environment loading, API versioning, CORS/CSRF policy and structured logging.
2. **Schema** — implement PostgreSQL models, constraints, indexes and import commands for preserved identifiers; add migrations and seed administrative/static data.
3. **Catalog/evidence APIs** — destinations, attractions, fees, hours, access rules and source observations.
4. **Auth and trip persistence** — registration, roles, guest session tokens, ownership checks, favourites and saved trips.
5. **Recommendation service** — load the existing model read-only, expose versioned inference and persist recommendation history.
6. **Planner and budget** — constraint validation, day/activity generation, rule-based budget items and explicit assumptions.
7. **Provider-neutral integration layer** — cache repository, status model, timeouts and adapter interfaces; defer provider calls until authorization is approved.
8. **React client** — page shell, auth, explore/details, planner/results, trips/favourites/admin views, Leaflet map and accessibility.
9. **Verification/deployment** — API tests, model regression tests, import idempotency, security review, Supabase configuration and deployment checks.

Each phase should end with tests and a small commit. Avoid microservices, background queues and live integrations until the monolith works with static/fallback data.
