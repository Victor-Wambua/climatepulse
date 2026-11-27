"""Environment-driven settings. Secrets come only from the environment (see .env.example)."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def _bool(v: str | None, default: bool = False) -> bool:
    if v is None:
        return default
    return v.strip().lower() in {"1", "true", "yes", "on"}


@dataclass(frozen=True)
class Settings:
    env: str = "dev"  # dev | test | staging
    database_url: str = "sqlite:///./climatepulse.db"
    secret_key: str = "dev-only-insecure-secret-change-me"  # noqa: S105
    field_key: str = ""  # urlsafe-base64 Fernet key for encrypting TOTP secrets / phone numbers
    upload_dir: Path = field(default_factory=lambda: Path("./uploads"))
    max_upload_bytes: int = 2 * 1024 * 1024
    cookie_secure: bool = False
    tiles_url: str = ""  # empty = map tile provider OFF (default)
    tiles_attribution: str = ""
    live_fetch: bool = False  # live provider fetching is OFF unless explicitly enabled
    openmeteo_noncommercial_ack: bool = False
    contact_email: str = "ops@example.invalid"
    mail_from: str = "alerts@climatepulse.invalid"
    session_idle_minutes: int = 30
    delivery_max_attempts: int = 3
    delivery_backoff_minutes: tuple[int, ...] = (5, 30)
    max_cap_bytes: int = 262144

    @property
    def is_prod_like(self) -> bool:
        return self.env == "staging"


def get_settings() -> Settings:
    e = os.environ.get
    return Settings(
        env=e("CP_ENV", "dev"),
        database_url=e("CP_DATABASE_URL", "sqlite:///./climatepulse.db"),
        secret_key=e("CP_SECRET_KEY", Settings.secret_key),
        field_key=e("CP_FIELD_KEY", ""),
        upload_dir=Path(e("CP_UPLOAD_DIR", "./uploads")),
        max_upload_bytes=int(e("CP_MAX_UPLOAD_BYTES", str(2 * 1024 * 1024))),
        cookie_secure=_bool(e("CP_COOKIE_SECURE")),
        tiles_url=e("CP_TILES_URL", ""),
        tiles_attribution=e("CP_TILES_ATTRIBUTION", ""),
        live_fetch=_bool(e("CP_LIVE_FETCH")),
        openmeteo_noncommercial_ack=_bool(e("CP_OPENMETEO_NONCOMMERCIAL_ACK")),
        contact_email=e("CP_CONTACT_EMAIL", "ops@example.invalid"),
        mail_from=e("CP_MAIL_FROM", "alerts@climatepulse.invalid"),
    )
