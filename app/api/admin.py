from __future__ import annotations

from fastapi import APIRouter, BackgroundTasks, Depends

from app.api.deps import verify_admin_access
from app.core.db import get_connection

router = APIRouter(dependencies=[Depends(verify_admin_access)])


@router.post("/jobs/run/{job_id}")
async def run_job(job_id: str, background_tasks: BackgroundTasks):
    from app.engine.pipeline import run_pipeline

    background_tasks.add_task(run_pipeline, "ceb")
    return {"status": "started", "job_id": job_id}


@router.get("/runs")
async def list_runs():
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT * FROM job_runs ORDER BY started_at DESC LIMIT 50"
        ).fetchall()
    return [dict(r) for r in rows]


@router.get("/parser/failures")
async def parser_failures():
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT * FROM source_fetches WHERE error_text != '' ORDER BY fetched_at DESC LIMIT 50"
        ).fetchall()
    return [dict(r) for r in rows]
