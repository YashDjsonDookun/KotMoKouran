"""Optional HTTP calls to FastAPI admin routes (same env as the API server)."""

from __future__ import annotations

import os


def api_base_url() -> str:
    return os.environ.get("KOTMOKOURAN_API_BASE", "http://127.0.0.1:8000").rstrip("/")


def admin_api_headers() -> dict[str, str]:
    """Send this dict on requests to POST /jobs/run/*, GET /runs, GET /parser/failures."""
    key = os.environ.get("KOTMOKOURAN_ADMIN_API_KEY", "").strip()
    if not key:
        return {}
    return {"X-Admin-Api-Key": key}
