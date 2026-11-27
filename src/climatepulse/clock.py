"""Injectable clock so stale/expiry/quiet-hour logic is testable with a fake clock."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta, timezone

EAT = timezone(timedelta(hours=3), "EAT")  # Kenya has no daylight saving: fixed offset is correct


class Clock:
    def now(self) -> datetime:
        return datetime.now(UTC)


class FakeClock(Clock):
    def __init__(self, start: datetime):
        if start.tzinfo is None:
            raise ValueError("FakeClock needs an aware datetime")
        self._now = start.astimezone(UTC)

    def now(self) -> datetime:
        return self._now

    def advance(self, **kw: float) -> None:
        self._now += timedelta(**kw)

    def set(self, when: datetime) -> None:
        self._now = when.astimezone(UTC)


def eat(dt: datetime) -> datetime:
    return dt.astimezone(EAT)


def fmt_eat(dt: datetime | None) -> str:
    if dt is None:
        return "—"
    return eat(dt).strftime("%a %d %b %Y, %H:%M EAT")


def human_delta(hours: float) -> str:
    h = abs(hours)
    if h < 1:
        return f"{max(1, round(h * 60))} min"
    if h < 48:
        return f"{round(h)} h"
    return f"{round(h / 24)} days"


def ago(dt: datetime, now: datetime) -> str:
    d = (now - dt).total_seconds() / 3600
    return f"{human_delta(d)} ago" if d >= 0 else f"in {human_delta(d)}"
