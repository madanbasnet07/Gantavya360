# Database Implementation

Phase 8 implements the first domain batch on SQLite: `accounts.UserPreference`, geography (`Province`, `District`, `LocalUnit`), `Destination`/`DestinationTag`, attraction evidence (`Attraction`, `AdmissionFee`, `OpeningHour`, `AccessRule`), transport (`TransportRoute`, `FareObservation`) and common `DataSource`/`EvidenceObservation`.

The custom user model remains `accounts.User`. Money uses `DecimalField`; interest scores are constrained to 0–5; source IDs and route/attraction IDs are unique; nullable fields remain nullable when evidence is absent. Retrieval freshness, verification quality, environment and readiness remain separate concepts in the schema design and import mapping.

Initial domain migrations are applied to local SQLite. Supabase/PostgreSQL is intentionally not connected yet. Trips, itinerary, budget, recommendation-history and live provider models remain deferred.
