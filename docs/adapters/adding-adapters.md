# Adding a new source adapter

## 1. Fetch layer

Create `app/adapters/<source>/fetcher.py` using `httpx` and project `fetch.*` settings. Persist raw bytes or HTML under `data/raw/<source>/…` and log into `source_fetches` using the same fields as CEB for consistency.

## 2. Parse and normalize

- **Parser**: Produce a list of `OutageCandidate` or a parallel intermediate model.  
- **Normalizer**: Map to `OutageEvent`, set `source_id`, URLs, and stable keys compatible with `dedup` (`compute_event_key` / `record_hash`).

## 3. Pipeline branch

Extend `run_pipeline` in `app.engine.pipeline` with `elif source == "your_source":` calling your fetch/parse/normalize chain. Reuse `dedup`, `create_version`, `compute_status`, and `mark_cleared_events`.

## 4. CLI and scheduler

Add the name to Typer commands in `app.cli` and schedule jobs if polling is required (mirror `fast_poll_job`).

## 5. Tests

Add `tests/unit/adapters/test_<source>_*.py` with fixture HTML and golden outputs. Use `respx` or recorded responses for HTTP.

## 6. Documentation

Describe URL, auth, rate limits, and field mapping in `docs/adapters/<source>.md`. Update [Architecture overview](../architecture/overview.md) if the data flow differs materially.

## 7. Legal and etiquette

Respect robots.txt and terms of use for each utility site. Set a descriptive `User-Agent` and backoff consistent with `fetch.max_retries` / `retry_wait_seconds` to avoid hammering fragile endpoints.
