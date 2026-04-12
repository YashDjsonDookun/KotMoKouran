# CEB adapter

Official page: `https://ceb.mu/customer-corner/power-outage-information` (`CEB_URL` in `app.adapters.ceb.fetcher`).

## Fetch

- **Client**: `httpx` with `fetch.timeout_seconds`, `fetch.user_agent`, retries on transport/timeout errors (`tenacity`).  
- **Artifacts**: HTML written to `data/raw/ceb/<date>/power-outage-information_<HHMMSS>.html`; companion `fetch_manifest.json` appends metadata.  
- **DB**: Rows in `source_fetches` record status, timing, hash, and errors.

## `arDistrictLocations`

The page embeds a JavaScript object:

```text
var arDistrictLocations = { ... };
```

`extract_district_data` (`parser.py`) regex-captures the `{ ... }` block, parses JSON (with a slash-escape fallback), yielding a **dict** whose keys are district identifiers and values are **HTML fragments** (table markup per district).

## Stale rows and clearing

After each successful fetch, the pipeline:

- Assigns a stable **`event_id`** from normalized fields (including street text and the raw French date line in `description_raw` so distinct table rows do not collide).
- **Deduplicates** multiple parser rows that would share the same key within one fetch.
- Marks SQLite rows **cleared** when their `event_id` no longer appears on the current page **and** their **identity fingerprint** (district, locality, street, start time) does not match any row in the current fetch—so outages are not cleared solely because the key algorithm changed while CEB still lists the same notice.

Operators who need a clean slate can reinitialize the database; see the root **README** section on resetting `state/kotmokouran.db`.

## Parse path

For each district entry, `parse_district_table` walks `<tr>` / `<td>`: date text (French), locality, streets. `parse_french_date` interprets weekday/month names in Mauritius time (`Indian/Mauritius`). Results become `OutageCandidate` rows, then `normalize_candidates` in `normalizer.py` produces `OutageEvent` instances with stable `event_id` derivation via the engine.

## Failure modes

Missing `arDistrictLocations`, JSON decode errors, or HTML structure drift surface as parser errors and admin/API failure listings.

## Testing

Unit tests cover extraction, table parsing, and French month variants. When the live page changes, capture a redacted HTML fixture, add it to `tests/unit/adapters/`, and adjust regex or cell indices deliberately rather than patching in production only.
