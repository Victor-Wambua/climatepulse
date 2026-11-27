"""View-model builders shared by the HTML pages and the JSON API."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from ..clock import ago, human_delta
from ..content import precautions_for
from ..domain import HAZARD_LABEL, Hazard, SourceClass, Voice
from ..models import ForecastSnapshot, GuidanceItem, Observation, Place, Risk, Source
from ..sources.forecast import latest_forecast
from ..stale import SourceHealth, risk_is_active, source_health

WINDOWS = {"now": 0, "24": 24, "72": 72, "168": 168}
WINDOW_LABEL = {"now": "now", "24": "next 24 hours", "72": "next 3 days", "168": "next 7 days"}


@dataclass
class Card:
    risk: Risk
    voice: Voice
    stale: bool
    health: SourceHealth
    rel: str
    published_ago: str
    precautions: list[GuidanceItem] = field(default_factory=list)
    sector_actions: list[str] = field(default_factory=list)


def resolve_place(db: Session, county: str | None, sub: str | None) -> tuple[Place, Place | None]:
    """Return (county, subcounty|None). Unknown ids fall back to Nairobi, so a bad URL never errors."""
    c = db.get(Place, county) if county else None
    if c is None or c.kind != "county":
        c = db.get(Place, "nairobi") or db.scalars(select(Place).where(Place.kind == "county")).first()
        sub = None
    if c is None:
        raise RuntimeError("c missing")
    sp = None
    if sub:
        sp = db.get(Place, sub) or db.get(Place, f"{c.id}:{sub}")
        if sp is None or sp.parent_id != c.id:
            sp = None
    return c, sp


def active_risks(db: Session, now: datetime, window_h: int, layer: str = "all") -> list[Risk]:
    until = now + timedelta(hours=window_h)
    rows = db.scalars(select(Risk).options(joinedload(Risk.source), joinedload(Risk.message)).where(Risk.valid_to >= now)).unique()
    out = []
    for r in rows:
        if not risk_is_active(r, now, until):
            continue
        if layer != "all" and r.hazard.value != layer:
            continue
        out.append(r)
    return out


def make_card(db: Session, r: Risk, now: datetime, sector: str | None = None) -> Card:
    f, t = r.valid_from, r.valid_to
    rel = f"starts in {human_delta((f - now).total_seconds() / 3600)}" if f > now else f"ends in {human_delta((t - now).total_seconds() / 3600)}"
    health = source_health(r.source, now)
    c = Card(r, r.voice, health.is_stale, health, rel, ago(r.published_at, now))
    c.precautions = precautions_for(db, r.hazard.value, sector)
    c.sector_actions = list(r.actions.get(sector or "", [])) if sector else []
    return c


@dataclass
class CountyRow:
    place: Place
    official_level: int
    guidance_level: int
    stale: bool
    n_official: int
    n_guidance: int


def county_rows(db: Session, now: datetime, window_h: int, layer: str, risks: list[Risk] | None = None) -> list[CountyRow]:
    risks = risks if risks is not None else active_risks(db, now, window_h, layer)
    rows = []
    for p in db.scalars(select(Place).where(Place.kind == "county").order_by(Place.name)):
        mine = [r for r in risks if p.id in (r.place_ids or [])]
        off = [r for r in mine if r.voice is Voice.OFFICIAL]
        gd = [r for r in mine if r.voice is Voice.GUIDANCE]
        rows.append(CountyRow(p, max((r.level for r in off), default=0), max((r.level for r in gd), default=0),
                              any(source_health(r.source, now).is_stale for r in mine), len(off), len(gd)))
    return rows


def risks_for_county(risks: list[Risk], county_id: str) -> tuple[list[Risk], list[Risk]]:
    mine = [r for r in risks if county_id in (r.place_ids or [])]
    off = sorted((r for r in mine if r.voice is Voice.OFFICIAL), key=lambda r: (-r.level, r.valid_to))
    gd = sorted((r for r in mine if r.voice is Voice.GUIDANCE), key=lambda r: (-r.level, r.valid_to))
    return off, gd


def conditions_for(db: Session, county: Place, now: datetime) -> tuple[ForecastSnapshot | None, SourceHealth | None]:
    snap = latest_forecast(db, county.id)
    if snap is None:
        return None, None
    return snap, source_health(snap.source, now)


def community_for(db: Session, county_id: str, limit: int = 6) -> list[Observation]:
    q = (select(Observation).where(Observation.status != "rejected", (Observation.place_id == county_id) | Observation.place_id.like(f"{county_id}:%"))
         .order_by(Observation.created_at.desc()).limit(limit))
    return list(db.scalars(q))


def data_gaps(place: Place, sub: Place | None, off: list[Risk], snap: ForecastSnapshot | None) -> list[str]:
    gaps = []
    p = sub or place
    if p.station_km:
        gaps.append(f"Nearest observing station is about {p.station_km} km from {p.name} (demonstration value).")
    if sub is not None and sub.gap_note:
        gaps.append(sub.gap_note)
    if place.kind == "county" and sub is None:
        gaps.append("County-level view: pick a subcounty for finer detail where data exists (demonstration data covers 6 counties).")
    if off:
        gaps.append("Warning areas are matched to counties by reference point, not administrative boundary, so edges are approximate.")
    if snap is not None:
        gaps.append("Model forecasts use a grid of about 11 km: local detail (hills, lake shore, drainage) is not resolved.")
    else:
        gaps.append("No forecast has been retrieved for this place yet.")
    return gaps


def hazard_options() -> list[tuple[str, str]]:
    return [(h.value, HAZARD_LABEL[h]) for h in Hazard]


def source_rows(db: Session, now: datetime) -> list[tuple[Source, SourceHealth]]:
    return [(s, source_health(s, now)) for s in db.scalars(select(Source).order_by(Source.source_class, Source.id))]


def class_label(c: SourceClass) -> str:
    return {SourceClass.OFFICIAL_WARNING: "Official warning", SourceClass.FORECAST_GUIDANCE: "Forecast guidance",
            SourceClass.COMMUNITY_OBSERVATION: "Community observation"}[c]
