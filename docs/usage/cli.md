# CLI

Entry point: `python -m app` or the `kotmokouran` console script from `pyproject.toml` (Typer app in `app.cli`).

## Commands

| Command | Description |
|---------|-------------|
| `fetch [ceb]` | Fetch CEB HTML, parse `arDistrictLocations`, normalize to events; prints count. Exits with error if fetch fails. |
| `pipeline [ceb]` | Full ingestion: fetch, parse, dedup, version, SQLite upserts, clear stale events, then `run_matching()`. |
| `init-db` | Create `state/kotmokouran.db` and apply schema. |
| `serve` | Start Uvicorn on `api.host` / `api.port` from settings; reload follows `app.debug`. |

## Examples

```bash
python -m app fetch ceb
python -m app pipeline ceb
python -m app init-db
python -m app serve
```

Unknown `fetch` or `pipeline` source arguments print an error and exit with code 1.

## API-only alternative

For development you can also run:

```bash
uvicorn app.api.main:app --host 0.0.0.0 --port 8000 --reload
```

This matches what `launch.sh dev` uses for the API process.
