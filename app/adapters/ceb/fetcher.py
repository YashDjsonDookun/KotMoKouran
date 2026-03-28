from __future__ import annotations

import hashlib
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

import httpx
import orjson
from tenacity import retry, stop_after_attempt, wait_fixed, retry_if_exception_type

from app.core.config import get_settings
from app.core.logging import get_logger

logger = get_logger("ceb.fetcher")

CEB_URL = "https://ceb.mu/customer-corner/power-outage-information"


class FetchResult:
    def __init__(
        self,
        html: str,
        url: str,
        http_status: int,
        duration_ms: int,
        content_hash: str,
        raw_file_path: str,
        fetched_at: datetime,
        error: str = "",
    ):
        self.html = html
        self.url = url
        self.http_status = http_status
        self.duration_ms = duration_ms
        self.content_hash = content_hash
        self.raw_file_path = raw_file_path
        self.fetched_at = fetched_at
        self.error = error

    @property
    def ok(self) -> bool:
        return self.http_status == 200 and not self.error


def _http_get(url: str, timeout: int, user_agent: str) -> httpx.Response:
    with httpx.Client(timeout=timeout, follow_redirects=True) as client:
        @retry(
            stop=stop_after_attempt(3),
            wait=wait_fixed(5),
            retry=retry_if_exception_type((httpx.TransportError, httpx.TimeoutException)),
        )
        def _do_get() -> httpx.Response:
            return client.get(url, headers={"User-Agent": user_agent})
        return _do_get()


def fetch_ceb_page(url: str | None = None) -> FetchResult:
    settings = get_settings()
    target_url = url or CEB_URL
    fc = settings.fetch

    logger.info("fetching_ceb_page", url=target_url)

    start = time.monotonic()
    fetched_at = datetime.now(timezone.utc)
    try:
        resp = _http_get(target_url, fc.timeout_seconds, fc.user_agent)
        duration_ms = int((time.monotonic() - start) * 1000)
        html = resp.text
        content_hash = hashlib.sha256(html.encode()).hexdigest()[:16]

        raw_path = _save_snapshot(html, fetched_at, settings)
        _save_manifest(target_url, resp.status_code, duration_ms, content_hash, raw_path, fetched_at)

        logger.info(
            "fetch_complete",
            status=resp.status_code,
            duration_ms=duration_ms,
            content_hash=content_hash,
        )

        return FetchResult(
            html=html,
            url=target_url,
            http_status=resp.status_code,
            duration_ms=duration_ms,
            content_hash=content_hash,
            raw_file_path=str(raw_path),
            fetched_at=fetched_at,
        )

    except Exception as exc:
        duration_ms = int((time.monotonic() - start) * 1000)
        logger.error("fetch_failed", error=str(exc), duration_ms=duration_ms)
        return FetchResult(
            html="",
            url=target_url,
            http_status=0,
            duration_ms=duration_ms,
            content_hash="",
            raw_file_path="",
            fetched_at=fetched_at,
            error=str(exc),
        )


def _save_snapshot(html: str, fetched_at: datetime, settings: Optional["Settings"] = None) -> Path:
    if settings is None:
        settings = get_settings()
    date_str = fetched_at.strftime("%Y-%m-%d")
    raw_dir = settings.project_root / settings.paths.data_raw / "ceb" / date_str
    raw_dir.mkdir(parents=True, exist_ok=True)

    ts = fetched_at.strftime("%H%M%S")
    filepath = raw_dir / f"power-outage-information_{ts}.html"
    filepath.write_text(html, encoding="utf-8")
    return filepath


def _save_manifest(
    url: str,
    status: int,
    duration_ms: int,
    content_hash: str,
    raw_path: Path,
    fetched_at: datetime,
) -> None:
    settings = get_settings()
    manifest_dir = raw_path.parent
    manifest_path = manifest_dir / "fetch_manifest.json"

    entry = {
        "url": url,
        "http_status": status,
        "duration_ms": duration_ms,
        "content_hash": content_hash,
        "raw_file_path": str(raw_path),
        "fetched_at": fetched_at.isoformat(),
    }

    entries = []
    if manifest_path.exists():
        try:
            entries = orjson.loads(manifest_path.read_bytes())
        except Exception:
            entries = []

    entries.append(entry)
    manifest_path.write_bytes(orjson.dumps(entries, option=orjson.OPT_INDENT_2))
