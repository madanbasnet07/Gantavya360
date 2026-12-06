# User Flows

## Guest planning

Home → Explore Nepal → Destination Details → Plan a Trip → choose dates, travellers, budget, pace and must-visits → generate preview → review itinerary and assumptions → optionally register to save.

## Registered planning

Login → set preferences → For You → select destinations/attractions → Plan a Trip → regenerate under constraints → save to My Trips → edit dates, activities or budget → view cached/live status.

## Favourites

Authenticated user opens destination or attraction → selects favourite → API enforces unique user/entity pair → Favourites page supports filtering and removal.

## Admin review

Admin Dashboard → source/observation queue → inspect evidence and conflicts → update verification quality/status → publish audit timestamp → invalidate affected caches if required.

## Failure states

Provider timeout or quota shows cached data with a timestamp; no cache shows documented estimate or `UNAVAILABLE`. Sandbox prices are visibly labelled and excluded from production booking claims.
