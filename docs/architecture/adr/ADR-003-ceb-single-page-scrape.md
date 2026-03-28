# ADR-003: CEB embeds all outage data in one page

## Status

Accepted

## Date

2026-03 (project baseline)

## Context

CEB publishes outage information at `https://ceb.mu/customer-corner/power-outage-information`. Early assumptions might include paginated APIs or per-district fetches. A public JSON feed was not documented as stable at project inception.

## Decision

Treat the page as the **single source of truth**: all district tables are embedded in one JavaScript global, `var arDistrictLocations = { ... };`. The adapter uses a regex to extract that object, `json.loads` the payload, then parses each district’s HTML fragment into rows (date, locality, streets).

## Alternatives considered

- **Per-district URLs**: Not offered as a stable contract; would multiply requests without guarantee of consistency.
- **Headless browser**: Heavier operationally; unnecessary while the variable remains inline.

## Consequences

- **Positive**: One HTTP GET per poll; simpler rate limiting; full snapshot for raw archival.
- **Negative**: Site redesign or script rename breaks parsing; large HTML payloads.
- **Mitigation**: Raw HTML retention, `source_fetches` error logging, admin “Parser failures” view, and versioned parser tests under `tests/unit/adapters/`.

## Review

If CEB publishes a documented API, add a parallel adapter and cut over behind configuration rather than deleting HTML parsing immediately.
