from __future__ import annotations

import os
from pathlib import Path
from typing import Any

import yaml
from pydantic import BaseModel, SecretStr, field_validator

_PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
_DEFAULT_CONFIG = _PROJECT_ROOT / "configs" / "app.yaml"


class AppConfig(BaseModel):
    name: str = "KotMoKouran"
    version: str = "0.1.0"
    timezone: str = "Indian/Mauritius"
    debug: bool = False


class PathsConfig(BaseModel):
    data_raw: str = "data/raw"
    data_normalized: str = "data/normalized"
    data_curated: str = "data/curated"
    data_exports: str = "data/exports"
    state_dir: str = "state"
    logs_dir: str = "logs"
    db_file: str = "state/kotmokouran.db"

    @field_validator("state_dir")
    @classmethod
    def reject_stated_typo(cls, v: str) -> str:
        s = (v or "").strip()
        if s == "stated":
            raise ValueError(
                'paths.state_dir cannot be "stated" (common typo). Use "state".'
            )
        return v

    @field_validator("db_file")
    @classmethod
    def reject_stated_in_db_path(cls, v: str) -> str:
        norm = (v or "").replace("\\", "/")
        if norm.startswith("stated/") or "/stated/" in norm:
            raise ValueError(
                'paths.db_file must live under "state/", not "stated/". Fix configs/app.yaml.'
            )
        return v

    def resolve(self, root: Path | None = None) -> dict[str, Path]:
        base = root or _PROJECT_ROOT
        return {k: base / v for k, v in self.model_dump().items()}


class SchedulerConfig(BaseModel):
    fast_poll_minutes: int = 5
    medium_poll_minutes: int = 15
    daily_hour: int = 2
    daily_minute: int = 0


class FetchConfig(BaseModel):
    timeout_seconds: int = 30
    max_retries: int = 3
    retry_wait_seconds: int = 5
    user_agent: str = "KotMoKouran/0.1 (+https://github.com/kotmokouran)"


class MatchingConfig(BaseModel):
    fuzzy_threshold: int = 70
    street_token_weight: float = 0.6
    locality_weight: float = 0.3
    district_weight: float = 0.1


class AlertsConfig(BaseModel):
    cooldown_minutes: int = 60
    quiet_hours_start: str = "22:00"
    quiet_hours_end: str = "06:00"
    daily_digest_hour: int = 7


class EmailConfig(BaseModel):
    enabled: bool = False
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_user: str = ""
    smtp_password: SecretStr = SecretStr("")
    from_address: str = "alerts@kotmokouran.local"
    use_tls: bool = True


class TelegramConfig(BaseModel):
    enabled: bool = False
    bot_token: SecretStr = SecretStr("")
    default_chat_id: str = ""


class WebhookConfig(BaseModel):
    enabled: bool = False
    default_url: str = ""
    timeout_seconds: int = 10


class ApiConfig(BaseModel):
    host: str = "0.0.0.0"
    port: int = 8000
    cors_origins: list[str] = ["http://localhost:3000", "http://localhost:8501"]


class AuthConfig(BaseModel):
    """JWT auth for per-user saved addresses and subscriptions (FOSS: PyJWT + Argon2)."""

    jwt_secret: SecretStr = SecretStr("dev-only-set-kotmokouran-jwt-secret-in-production")
    access_token_expire_minutes: int = 60 * 24 * 7  # 7 days
    password_min_length: int = 10


class AdminApiConfig(BaseModel):
    """HTTP admin routes (`/jobs/run/*`, `/runs`, `/parser/failures`). Key from env in production."""

    api_key: SecretStr = SecretStr("")
    access_token_expire_minutes: int = 720  # admin JWT from POST /auth/admin/token


class Settings(BaseModel):
    app: AppConfig = AppConfig()
    paths: PathsConfig = PathsConfig()
    scheduler: SchedulerConfig = SchedulerConfig()
    fetch: FetchConfig = FetchConfig()
    matching: MatchingConfig = MatchingConfig()
    alerts: AlertsConfig = AlertsConfig()
    email: EmailConfig = EmailConfig()
    telegram: TelegramConfig = TelegramConfig()
    webhook: WebhookConfig = WebhookConfig()
    api: ApiConfig = ApiConfig()
    auth: AuthConfig = AuthConfig()
    admin_api: AdminApiConfig = AdminApiConfig()

    @property
    def project_root(self) -> Path:
        return _PROJECT_ROOT

    def resolved_paths(self) -> dict[str, Path]:
        return self.paths.resolve(self.project_root)

    def ensure_dirs(self) -> None:
        for path in self.resolved_paths().values():
            if not path.suffix:
                path.mkdir(parents=True, exist_ok=True)
            else:
                path.parent.mkdir(parents=True, exist_ok=True)


def load_settings(config_path: Path | str | None = None) -> Settings:
    path = Path(config_path) if config_path else _DEFAULT_CONFIG
    if not path.exists():
        raw: dict[str, Any] = {}
    else:
        with open(path, encoding="utf-8") as f:
            raw = yaml.safe_load(f) or {}
    env_jwt = os.environ.get("KOTMOKOURAN_JWT_SECRET", "").strip()
    if env_jwt:
        auth_block = dict(raw.get("auth") or {})
        auth_block["jwt_secret"] = env_jwt
        raw["auth"] = auth_block
    env_admin_api = os.environ.get("KOTMOKOURAN_ADMIN_API_KEY", "").strip()
    admin_block = dict(raw.get("admin_api") or {})
    if env_admin_api:
        admin_block["api_key"] = env_admin_api
    raw["admin_api"] = admin_block
    return Settings(**raw)


_settings: Settings | None = None


def get_settings() -> Settings:
    global _settings
    if _settings is None:
        _settings = load_settings()
    return _settings


def reset_settings() -> None:
    global _settings
    _settings = None
