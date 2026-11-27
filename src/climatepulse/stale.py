"""Stale-data detection: every source has a configurable maximum age since its last successful retrieval."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta

from .models import Risk, Source


@dataclass(frozen=True)
class SourceHealth:
    state: str  # ok | stale | failing | never | disabled
    age: timedelta | None
    detail: str

    @property
    def is_stale(self) -> bool:
        return self.state in ("stale", "failing", "never")


def source_health(src: Source, now: datetime) -> SourceHealth:
    """Stale = last success older than max_age_minutes (or never succeeded). 'failing' = stale AND last attempt errored."""
    if not src.enabled:
        return SourceHealth("disabled", None, "Source switched off")
    if src.last_success_at is None:
        return SourceHealth("never", None, "No successful retrieval yet")
    age = now - src.last_success_at
    if age > timedelta(minutes=src.max_age_minutes):
        failing = bool(src.last_error) and (src.last_attempt_at or src.last_success_at) > src.last_success_at
        return SourceHealth("failing" if failing else "stale", age, src.last_error or "Last success older than the allowed age")
    return SourceHealth("ok", age, "")


def risk_is_stale(risk: Risk, now: datetime) -> bool:
    return source_health(risk.source, now).is_stale


def risk_is_active(risk: Risk, now: datetime, until: datetime | None = None) -> bool:
    """Active = not cancelled/superseded, not expired, starts before ``until`` (default: now)."""
    if risk.cancelled or risk.superseded_by_id is not None:
        return False
    if risk.valid_to < now:
        return False
    return risk.valid_from <= (until or now)
