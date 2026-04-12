# Outage explorer

The PWA explorer experience (`ui-pwa/app/explorer/page.tsx` and related components) browses outages by geography using the **public** outage API—**guests** do not need to sign in.

## Data source

Outages come from `GET /outages/active`, `/outages/upcoming`, and `/outages/search` with optional filters. Rows mirror `outage_events` (district, locality, type, status, times, street text).

## District browsing

CEB uses Mauritius districts as keys inside `arDistrictLocations`; normalized events store a canonical `district` string. The UI typically groups or filters by that field (accordion or list patterns in `DistrictAccordion`).

## Types and status

- **Status**: `active`, `upcoming`, or `cleared` (cleared events may be hidden from default “current” views).  
- **Type**: `planned`, `unplanned`, or `unknown` from normalization.

## Related flows

- **Search page** — address-oriented lookup tied to matching endpoints.  
- **Saved** — persisted addresses and their status via `/addresses` APIs.

Keep `NEXT_PUBLIC_API_URL` pointed at the same API the explorer calls so device installs resolve data correctly.

## Empty states

When CEB returns no rows or parsing fails, the API may return empty arrays; the UI should surface a clear “no outages” or error message rather than a blank screen. Check `/parser/failures` if data is unexpectedly empty after a poll.

## Sorting

API list endpoints order by `start_time`; clients should not re-sort in a way that hides imminent windows unless the product spec calls for grouping by district first.
