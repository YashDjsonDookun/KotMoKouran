from __future__ import annotations

from contextlib import asynccontextmanager
from datetime import UTC, datetime

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.addresses import router as addresses_router
from app.api.admin import router as admin_router
from app.api.meta import router as meta_router
from app.api.outages import router as outages_router
from app.api.subscriptions import router as subscriptions_router
from app.core.config import get_settings
from app.core.db import init_db
from app.core.logging import setup_logging


@asynccontextmanager
async def lifespan(app: FastAPI):
    setup_logging()
    init_db()
    yield


app = FastAPI(
    title="KotMoKouran API",
    description="Power outage monitoring API for Mauritius",
    version="0.1.0",
    lifespan=lifespan,
)

settings = get_settings()
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.api.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(outages_router, prefix="/outages", tags=["outages"])
app.include_router(addresses_router, prefix="/addresses", tags=["addresses"])
app.include_router(subscriptions_router, prefix="/subscriptions", tags=["subscriptions"])
app.include_router(admin_router, tags=["admin"])
app.include_router(meta_router, prefix="/meta", tags=["meta"])


@app.get("/health")
async def health():
    return {"status": "ok", "timestamp": datetime.now(UTC).isoformat()}


@app.get("/alerts/history")
async def alert_history():
    from app.core.db import get_connection

    with get_connection() as conn:
        rows = conn.execute(
            "SELECT * FROM alert_deliveries ORDER BY sent_at DESC LIMIT 50"
        ).fetchall()
    return [dict(r) for r in rows]
