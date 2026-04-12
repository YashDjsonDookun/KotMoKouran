from __future__ import annotations

import csv
import sqlite3
import uuid
from datetime import datetime, timezone
from pathlib import Path

from app.core.config import get_settings
from app.core.db import get_connection, init_db
from app.core.logging import get_logger
from app.engine.dedup import deduplicate, detect_material_changes, find_existing_event
from app.engine.versioning import create_version
from app.engine.status import compute_status, mark_cleared_events
from app.models.outage import OutageEvent, build_fetch_identity_fingerprints

logger = get_logger("engine.pipeline")


def run_pipeline(source: str = "ceb") -> dict:
    """Run the full ingestion pipeline for a source."""
    settings = get_settings()
    init_db()

    now = datetime.now(timezone.utc)
    run_id = uuid.uuid4().hex[:16]
    stats = {"new": 0, "updated": 0, "unchanged": 0, "cleared": 0, "errors": 0}

    logger.info("pipeline_start", source=source, run_id=run_id)

    if source == "ceb":
        from app.adapters.ceb.fetcher import fetch_ceb_page
        from app.adapters.ceb.parser import parse_ceb_html
        from app.adapters.ceb.normalizer import normalize_candidates

        result = fetch_ceb_page()
        _record_source_fetch(source, result)

        if not result.ok:
            logger.error("pipeline_fetch_failed", error=result.error)
            _record_job_run(run_id, "fast_poll", now, "failed", stats, result.error)
            return stats

        candidates = parse_ceb_html(result.html)
        events = normalize_candidates(candidates)
    else:
        logger.error("unknown_source", source=source)
        return stats

    with get_connection() as conn:
        dedup_result = deduplicate(conn, events)

        for event in dedup_result.new_events:
            event.status = compute_status(event.start_time, event.end_time_expected, now)
            event.first_seen_at = now
            event.last_seen_at = now
            try:
                _insert_event(conn, event)
                create_version(conn, event, {}, result.raw_file_path)
                stats["new"] += 1
            except sqlite3.IntegrityError as err:
                msg = str(err).lower()
                if "unique" not in msg or "event_id" not in msg:
                    raise
                existing = find_existing_event(conn, event.event_id)
                if existing is None:
                    logger.error("event_id_unique_no_row", event_id=event.event_id)
                    raise
                changes = detect_material_changes(existing, event)
                _update_event(conn, event)
                create_version(conn, event, changes, result.raw_file_path)
                stats["updated"] += 1

        for event, changes in dedup_result.updated_events:
            event.status = compute_status(event.start_time, event.end_time_expected, now)
            event.last_seen_at = now
            _update_event(conn, event)
            create_version(conn, event, changes, result.raw_file_path)
            stats["updated"] += 1

        for event in dedup_result.unchanged_events:
            conn.execute(
                "UPDATE outage_events SET last_seen_at = ? WHERE event_id = ?",
                (now.isoformat(), event.event_id),
            )
            stats["unchanged"] += 1

        active_ids = dedup_result.active_event_ids
        page_fps = build_fetch_identity_fingerprints(events)
        stats["cleared"] = mark_cleared_events(
            conn, active_ids, fetch_identity_fingerprints=page_fps
        )

    from app.matching.runner import run_matching
    run_matching()

    _record_job_run(run_id, "fast_poll", now, "completed", stats)

    logger.info("pipeline_complete", **stats)
    return stats


def _insert_event(conn: sqlite3.Connection, event: OutageEvent) -> None:
    conn.execute(
        """INSERT INTO outage_events
           (event_id, source_id, source_url, country, territory, district, locality,
            street_text_raw, street_normalized, outage_type, status, title, description_raw,
            start_time, end_time_expected, notice_date, first_seen_at, last_seen_at,
            cleared_at, record_hash, parser_version)
           VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
        (
            event.event_id, event.source_id, event.source_url, event.country,
            event.territory, event.district, event.locality,
            event.street_text_raw, event.street_normalized,
            event.outage_type.value, event.status.value, event.title, event.description_raw,
            event.start_time.isoformat() if event.start_time else None,
            event.end_time_expected.isoformat() if event.end_time_expected else None,
            event.notice_date.isoformat() if event.notice_date else None,
            event.first_seen_at.isoformat() if event.first_seen_at else None,
            event.last_seen_at.isoformat() if event.last_seen_at else None,
            event.cleared_at.isoformat() if event.cleared_at else None,
            event.record_hash, event.parser_version,
        ),
    )


def _update_event(conn: sqlite3.Connection, event: OutageEvent) -> None:
    conn.execute(
        """UPDATE outage_events SET
           street_text_raw=?, street_normalized=?, outage_type=?, status=?,
           start_time=?, end_time_expected=?, last_seen_at=?, record_hash=?
           WHERE event_id=?""",
        (
            event.street_text_raw, event.street_normalized,
            event.outage_type.value, event.status.value,
            event.start_time.isoformat() if event.start_time else None,
            event.end_time_expected.isoformat() if event.end_time_expected else None,
            event.last_seen_at.isoformat() if event.last_seen_at else None,
            event.record_hash, event.event_id,
        ),
    )


def _record_source_fetch(source: str, result: "FetchResult") -> None:
    """Persist fetch metadata to the source_fetches DB table."""
    fetch_id = uuid.uuid4().hex[:16]
    try:
        with get_connection() as conn:
            conn.execute(
                """INSERT INTO source_fetches
                   (fetch_id, source_id, url, fetched_at, http_status, duration_ms,
                    content_hash, raw_file_path, parser_used, error_text)
                   VALUES (?,?,?,?,?,?,?,?,?,?)""",
                (
                    fetch_id, f"{source}_mu", result.url, result.fetched_at.isoformat(),
                    result.http_status, result.duration_ms, result.content_hash,
                    result.raw_file_path, "ceb_parser_v1", result.error,
                ),
            )
    except Exception as exc:
        logger.warning("record_source_fetch_failed", error=str(exc))


def _record_job_run(
    run_id: str, job_id: str, started_at: datetime, status: str,
    stats: dict, error: str = "",
) -> None:
    settings = get_settings()
    finished = datetime.now(timezone.utc)
    total = stats.get("new", 0) + stats.get("updated", 0) + stats.get("unchanged", 0)

    try:
        with get_connection() as conn:
            conn.execute(
                """INSERT INTO job_runs
                   (run_id, job_id, started_at, finished_at, status,
                    records_processed, errors, notes)
                   VALUES (?,?,?,?,?,?,?,?)""",
                (
                    run_id, job_id, started_at.isoformat(), finished.isoformat(),
                    status, total, stats.get("errors", 0), error,
                ),
            )
    except Exception as exc:
        logger.warning("record_job_run_db_failed", error=str(exc))

    csv_path = settings.project_root / settings.paths.state_dir / "job_runs.csv"
    write_header = not csv_path.exists() or csv_path.stat().st_size == 0
    with open(csv_path, "a", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        if write_header:
            writer.writerow(["run_id", "job_id", "started_at", "finished_at", "status", "records_processed", "errors", "notes"])
        writer.writerow([
            run_id, job_id, started_at.isoformat(), finished.isoformat(),
            status, total, stats.get("errors", 0), error,
        ])
