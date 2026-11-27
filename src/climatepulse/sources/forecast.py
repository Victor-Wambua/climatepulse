"""Forecast-provider adapter for Open-Meteo-shaped JSON, plus transparent threshold rules for forecast GUIDANCE.

Output of this module is only ever ``forecast_guidance`` (never official). Indicative levels are capped at 3.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta, timezone
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..crypto import sha256_hex
from ..domain import HAZARD_LABEL, Hazard, SourceClass
from ..models import ForecastSnapshot, Place, Risk, Source

METHOD_VERSION = "thresholds-v1"
# (hazard, daily field, [L1, L2, L3 thresholds], unit). Published here and in docs so they are inspectable.
THRESHOLDS: list[tuple[Hazard, str, tuple[float, float, float], str]] = [
    (Hazard.RAIN, "precipitation_sum", (20.0, 40.0, 80.0), "mm/day"),
    (Hazard.HEAT, "temperature_2m_max", (35.0, 38.0, 41.0), "°C"),
    (Hazard.WIND, "wind_gusts_10m_max", (50.0, 65.0, 80.0), "km/h"),
]


class ForecastError(ValueError):
    pass


@dataclass
class ParsedForecast:
    lat: float
    lon: float
    model_run_at: datetime
    current: dict[str, Any]
    daily: list[dict[str, Any]]


def _parse_time(v: str, offset_s: int = 0) -> datetime:
    """Open-Meteo returns naive local times plus ``utc_offset_seconds``; convert to aware UTC."""
    dt = datetime.fromisoformat(v)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone(timedelta(seconds=offset_s)))
    return dt.astimezone(UTC)


def parse_openmeteo(payload: str | bytes | dict[str, Any]) -> ParsedForecast:
    try:
        d = json.loads(payload) if isinstance(payload, (str, bytes)) else payload
        daily = d["daily"]
        days = daily["time"]
        cur = d.get("current", {})
        off = int(d.get("utc_offset_seconds", 0))
        rows = []
        for i, day in enumerate(days):
            rows.append({
                "date": day,
                "start_utc": _parse_time(day + "T00:00", off).isoformat(),
                "tmax": daily["temperature_2m_max"][i],
                "tmin": daily["temperature_2m_min"][i],
                "rain_mm": daily["precipitation_sum"][i],
                "gust_kmh": daily.get("wind_gusts_10m_max", [None] * len(days))[i],
                "rain_prob": daily.get("precipitation_probability_max", [None] * len(days))[i],
            })
        for r in rows:
            for k in ("tmax", "tmin", "rain_mm"):
                if r[k] is not None and not isinstance(r[k], (int, float)):
                    raise ForecastError(f"non-numeric {k}")
        current = {
            "time": cur.get("time"), "temp_c": cur.get("temperature_2m"), "humidity": cur.get("relative_humidity_2m"),
            "precip_mm": cur.get("precipitation"), "wind_kmh": cur.get("wind_speed_10m"), "gust_kmh": cur.get("wind_gusts_10m"),
        }
        run = _parse_time(cur["time"], off) if cur.get("time") else _parse_time(days[0] + "T00:00", off)
        return ParsedForecast(float(d["latitude"]), float(d["longitude"]), run, current, rows)
    except ForecastError:
        raise
    except (KeyError, ValueError, TypeError, IndexError, json.JSONDecodeError) as exc:
        raise ForecastError(f"unexpected forecast shape: {type(exc).__name__}: {str(exc)[:80]}") from exc


def store_forecast(s: Session, source: Source, place: Place, pf: ParsedForecast, now: datetime) -> ForecastSnapshot:
    snap = ForecastSnapshot(source_id=source.id, place_id=place.id, retrieved_at=now, model_run_at=pf.model_run_at,
                            current=pf.current, daily=pf.daily)
    s.add(snap)
    source.last_success_at = now
    source.last_error = ""
    s.flush()
    return snap


def latest_forecast(s: Session, place_id: str) -> ForecastSnapshot | None:
    return s.scalars(select(ForecastSnapshot).where(ForecastSnapshot.place_id == place_id)
                     .order_by(ForecastSnapshot.model_run_at.desc(), ForecastSnapshot.id.desc())).first()


def indicative_level(value: float | None, th: tuple[float, float, float]) -> int:
    if value is None:
        return 0
    return sum(1 for t in th if value >= t)


def derive_guidance(s: Session, source: Source, place: Place, snap: ForecastSnapshot, now: datetime) -> list[Risk]:
    """Create GUIDANCE risks (class forecast_guidance, hollow/dashed, 'not an official warning') from threshold rules."""
    out: list[Risk] = []
    if source.source_class is not SourceClass.FORECAST_GUIDANCE:
        raise ValueError("guidance can only be derived from a forecast_guidance source")
    for hazard, field_name, th, unit in THRESHOLDS:
        key = {"precipitation_sum": "rain_mm", "temperature_2m_max": "tmax", "wind_gusts_10m_max": "gust_kmh"}[field_name]
        hits = [(r, indicative_level(r.get(key), th)) for r in snap.daily]
        hits = [(r, lv) for r, lv in hits if lv >= 1]
        if not hits:
            continue
        peak_row, peak = max(hits, key=lambda x: (x[1], x[0].get(key) or 0))
        first = datetime.fromisoformat(hits[0][0]["start_utc"])
        last = datetime.fromisoformat(hits[-1][0]["start_utc"]) + timedelta(days=1)
        ref = f"guid:{source.id}:{place.id}:{hazard.value}:{sha256_hex(snap.model_run_at.isoformat())[:12]}"
        if s.scalar(select(Risk.id).where(Risk.ref == ref)):
            continue
        val = peak_row.get(key)
        r = Risk(
            ref=ref, source_class=SourceClass.FORECAST_GUIDANCE, source_id=source.id, message_id=None, hazard=hazard, level=min(peak, 3),
            title=f"Model guidance: {HAZARD_LABEL[hazard].lower()} possible around {place.name}",
            published_at=snap.model_run_at, valid_from=first, valid_to=last,
            certainty="Model output", urgency="", severity="",
            uncertainty=f"Indicative only. Model peak {val} {unit} on {peak_row['date']}; models can be wrong on timing and amount. "
                        "No official warning has been issued on the basis of this guidance.",
            why="Computer weather models suggest conditions worth watching. This is a heads-up, not a warning.",
            issuer=source.name, coverage_text=f"Model grid cell near {place.name} (grid resolution not local detail)",
            geometry={}, place_ids=[place.id if place.kind == "county" else (place.parent_id or place.id)],
            actions={"all": ["Check back for an official advisory from KMD before acting.", "Keep an indoor or alternative plan."]},
            data_class=source.data_class, is_synthetic=source.is_synthetic, alert_state="not_applicable",
        )
        s.add(r)
        out.append(r)
    s.flush()
    return out
