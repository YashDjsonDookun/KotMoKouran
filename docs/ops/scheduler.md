# Scheduler jobs

Implementation: `app.scheduler.runner` using **APScheduler** `BlockingScheduler`.

| Job id | Trigger | Handler | Purpose |
|--------|---------|---------|---------|
| `fast_poll` | `IntervalTrigger(minutes=fast_poll_minutes)` — default **5** | `fast_poll_job` | Calls `run_pipeline("ceb")` to fetch, parse, dedup, version, match |
| `daily_archive` | Cron at `scheduler.daily_hour` / `daily_minute` — default **02:00** | `daily_archive_job` | Currently logs only; hook for compaction or exports |
| `daily_digest` | Cron at hour `alerts.daily_digest_hour` — default **07:00** | `daily_digest_job` | Currently logs only; hook for digest alerts |

`medium_poll_minutes` exists in YAML but is **not** wired to a job yet.

## Operations

- Run alongside API in dev via `launch.sh` / `launch.ps1`.  
- Docker **scheduler** service runs `python -m app.scheduler.runner` with shared volumes for `data/`, `state/`, `logs/`.  
- Manual catch-up: `python -m app pipeline` or `POST /jobs/run/{job_id}` on the API.

## Concurrency

`max_instances=1` on interval jobs prevents overlapping pipeline runs if a poll overruns its period.

## Logs

Each trigger emits structured log lines (`fast_poll_triggered`, `daily_archive_triggered`, `daily_digest_triggered`) so log aggregators can alert if the process exits or stops scheduling.

## Timezone

Scheduler processes use the system timezone unless configured at the APScheduler level; outage times themselves are normalized with `Indian/Mauritius` in the CEB parser. Keep the host TZ consistent with operations expectations.

## Restarts

Container restarts reset the in-memory scheduler; combined with SQLite WAL this is safe, but expect a immediate `fast_poll` after boot—ensure dependency order in Compose so the API volume mounts are ready.
