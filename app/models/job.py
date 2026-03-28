from __future__ import annotations

from datetime import datetime
from typing import Optional

from pydantic import BaseModel


class JobRun(BaseModel):
    run_id: str = ""
    job_id: str
    started_at: Optional[datetime] = None
    finished_at: Optional[datetime] = None
    status: str = "pending"
    records_processed: int = 0
    errors: int = 0
    notes: str = ""


class SourceFetch(BaseModel):
    fetch_id: str = ""
    source_id: str
    url: str
    fetched_at: Optional[datetime] = None
    http_status: int = 0
    duration_ms: int = 0
    content_hash: str = ""
    raw_file_path: str = ""
    parser_used: str = ""
    error_text: str = ""
