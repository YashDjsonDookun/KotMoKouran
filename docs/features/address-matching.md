# Address matching

Matching connects **saved addresses** (or ad-hoc strings) to **active** and **upcoming** outages in SQLite (`app.matching.engine`).

## Flow

1. **Pipeline**: After each successful CEB ingest, `run_matching()` clears `is_currently_relevant` on all matches, recomputes matches for every active `saved_addresses` row, and upserts `address_matches`.
2. **API**: `POST /addresses/match` builds a temporary `SavedAddress` and returns scored matches without persisting.

## Logic summary

- **Normalization** (`app.matching.textnorm`): Before comparing, text is lowercased, **Unicode accents removed** (e.g. Floréal ↔ floreal), **hyphens and punctuation become spaces** (e.g. Rose-Hill ↔ rosehill via compact comparison), and whitespace is collapsed.
- **District**: If the address includes a district, it must match the event’s district after normalization; spacing/hyphen-only differences use a **compact alphanumeric** equality check.
- **Locality**: Exact normalized match adds score; otherwise the best of RapidFuzz `token_set_ratio` and **ratio on compact** (letters/digits only) must meet `matching.fuzzy_threshold` (default 70) so e.g. `rosehill` matches `Rose-Hill`.
- **Street**: Scores use `token_set_ratio` plus, for queries with at least **4 alphanumeric characters**, `partial_ratio` and `partial_token_sort_ratio` so a single token (e.g. `sivananda`) can match `Avenue Sivananda, …` in `street_normalized`.
- **Free-text search**: If district and locality are **empty** (typical PWA search box), and street-level scores are weak, the query is also matched against a normalized blob of **district + locality + street** from the event so short ad-hoc strings still find the right outage.
- **SQL scope**: Active/upcoming events are loaded without a strict SQL district filter so matching uses the same normalization rules end-to-end.

## Confidence

Returned `match_confidence` is a **0–1** float (capped at 1.0). `match_reason` lists human-readable steps (for example `district exact`, `locality fuzzy 85%`, `street token overlap 92%`). Higher confidence sorts first in `/addresses/{id}/status`.

## Configuration

Tune sensitivity with `matching.fuzzy_threshold` in `configs/app.yaml`. Weight keys in YAML describe intended emphasis; the implemented blend is coded in `match engine` and may diverge until wired to config.

## Admin workflows

### Matching QA page

Use the Streamlit **Address Matching QA** page to test arbitrary addresses against live DB data. Enter district, locality, and street separately or a full address string. Results show each matching outage with confidence score, reason breakdown, and full event details (district, locality, status, type, street, time period).

### Saved Addresses page

The **Saved Addresses** page provides full CRUD:

- **Add** addresses with label, full address, district, locality, street, and matching mode (fuzzy or strict)
- **View** current outage matches with confidence scores inline on each address card
- **Run matching** on-demand for a single address
- **Activate/deactivate** addresses without deleting them
- **Delete** addresses and their associated matches

## No match

A zero-length `matches` array usually means district mismatch, fuzzy scores below threshold, or no active/upcoming outages in SQLite — verify pipeline health before tuning thresholds downward.
