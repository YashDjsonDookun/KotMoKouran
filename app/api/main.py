from __future__ import annotations

from contextlib import asynccontextmanager
from datetime import UTC, datetime

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.openapi.utils import get_openapi

from app.api.addresses import router as addresses_router
from app.api.admin import router as admin_router
from app.api.auth import router as auth_router
from app.api.meta import router as meta_router
from app.api.outages import router as outages_router
from app.api.subscriptions import router as subscriptions_router
from app.api.users import router as users_router
from app.api.watches import router as watches_router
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
    description=(
        "**Swagger /docs**\n\n"
        "- **User routes** (`/addresses`, `/users/me`, …): click **Authorize** and paste a JWT from "
        "`POST /auth/login` or `POST /auth/register`.\n"
        "- **Admin routes** (`/runs`, `/parser/failures`, `POST /jobs/run/{job_id}`): paste a JWT from "
        "`POST /auth/admin/token` (body `{\"secret\": \"…\"}` — same value as `KOTMOKOURAN_ADMIN_PASSWORD` "
        "and/or `KOTMOKOURAN_ADMIN_API_KEY`), **or** set the **AdminApiKey** header.\n\n"
        "The **Next.js app** uses **user** JWTs only; do not ship admin secrets or admin JWTs to browsers."
    ),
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
app.include_router(auth_router, prefix="/auth", tags=["auth"])
app.include_router(addresses_router, prefix="/addresses", tags=["addresses"])
app.include_router(subscriptions_router, prefix="/subscriptions", tags=["subscriptions"])
app.include_router(users_router, prefix="/users", tags=["users"])
app.include_router(watches_router, prefix="/watches", tags=["watches"])
app.include_router(admin_router, tags=["admin"])
app.include_router(meta_router, prefix="/meta", tags=["meta"])


def custom_openapi():
    if app.openapi_schema:
        return app.openapi_schema
    openapi_schema = get_openapi(
        title=app.title,
        version=app.version,
        description=app.description,
        routes=app.routes,
    )
    schemes = openapi_schema.setdefault("components", {}).setdefault("securitySchemes", {})
    schemes["BearerAuth"] = {
        "type": "http",
        "scheme": "bearer",
        "bearerFormat": "JWT",
        "description": (
            "User JWT from POST /auth/login or /auth/register, **or** admin JWT from POST /auth/admin/token."
        ),
    }
    schemes["AdminApiKey"] = {
        "type": "apiKey",
        "in": "header",
        "name": "X-Admin-Api-Key",
        "description": "Same value as KOTMOKOURAN_ADMIN_API_KEY (optional alternative to Bearer on admin routes).",
    }
    for path, methods in openapi_schema.get("paths", {}).items():
        is_admin = path == "/runs" or path == "/parser/failures" or path.startswith("/jobs/run/")
        if not is_admin:
            continue
        for method, op in methods.items():
            if method not in ("get", "post", "put", "patch", "delete") or not isinstance(op, dict):
                continue
            op["security"] = [{"BearerAuth": []}, {"AdminApiKey": []}]
    app.openapi_schema = openapi_schema
    return app.openapi_schema


app.openapi = custom_openapi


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
