"""Synthetic demonstration dataset. EVERYTHING here is labelled 'synthetic test data' / 'mock integration'.

Dates are generated relative to a clock so the demo always looks current; the generators are deterministic (seeded).
"""

from __future__ import annotations

import json
import random
from datetime import datetime, timedelta
from importlib import resources
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

from .clock import EAT, Clock
from .config import Settings
from .crypto import hash_password
from .domain import Role
from .gazetteer import counties, seed_places
from .ingest import ingest_cap
from .models import Observation, Organization, ReportedImpact, Source, User
from .sources.forecast import derive_guidance, parse_openmeteo, store_forecast
from .sources.rainfall import load_rainfall, parse_rainfall_csv
from .sources.registry import seed_sources

CAP_FIXTURES = ["rain_west", "flood_tana", "wind_coast", "storm_rift", "heat_north"]


def cap_fixture_text(name: str, now: datetime, *, sent_ago_h: float = 1.0, onset_in_h: float = 0.0, lasts_h: float = 36.0, ref_sent: datetime | None = None) -> str:
    raw = (resources.files("climatepulse") / "fixtures" / "cap" / f"{name}.xml").read_text(encoding="utf-8")
    sent = now - timedelta(hours=sent_ago_h)

    def f(d: datetime) -> str:
        return d.astimezone(EAT).strftime("%Y-%m-%dT%H:%M:%S+03:00")

    out = raw.replace("{{sent}}", f(sent)).replace("{{onset}}", f(now + timedelta(hours=onset_in_h))).replace("{{expires}}", f(now + timedelta(hours=lasts_h)))
    return out.replace("{{ref_sent}}", f(ref_sent or sent - timedelta(hours=2)))


def make_forecast_json(place_lat: float, place_lon: float, now: datetime, profile: str, seed: int) -> dict:
    rng = random.Random(seed)  # nosec B311 - synthetic fixture generator
    base_t = {"hot": 36.0, "wet": 24.0, "calm": 26.0, "cool": 21.0}[profile]
    days, tmax, tmin, rain, gust, prob = [], [], [], [], [], []
    for i in range(7):
        d = (now.astimezone(EAT) + timedelta(days=i)).date()
        days.append(d.isoformat())
        tmax.append(round(base_t + rng.uniform(-1.5, 3.5 if profile == "hot" else 1.5), 1))
        tmin.append(round(base_t - 9 + rng.uniform(-1, 1), 1))
        r = rng.uniform(0, 6)
        if profile == "wet" and i in (1, 2):
            r = rng.uniform(42, 70)
        rain.append(round(r, 1))
        gust.append(round(rng.uniform(18, 40), 1))
        prob.append(min(95, int(r * 1.5 + 10)))
    run = now.astimezone(EAT).replace(minute=0, second=0, microsecond=0) - timedelta(hours=3)
    return {
        "latitude": place_lat, "longitude": place_lon, "generationtime_ms": 0.4, "utc_offset_seconds": 10800, "timezone": "Africa/Nairobi",
        "current": {"time": run.strftime("%Y-%m-%dT%H:%M"), "temperature_2m": tmax[0] - 3, "relative_humidity_2m": 60,
                    "precipitation": 0.0, "wind_speed_10m": 11.5, "wind_gusts_10m": 22.0},
        "daily": {"time": days, "temperature_2m_max": tmax, "temperature_2m_min": tmin, "precipitation_sum": rain,
                  "wind_gusts_10m_max": gust, "precipitation_probability_max": prob},
        "_synthetic": True,
    }


RAIN_PLACES = {"nairobi": 1.0, "kisumu": 1.2, "garissa": 0.6, "turkana": 0.35, "mandera": 0.45, "marsabit": 0.5, "nakuru": 0.9, "mombasa": 1.1, "kitui": 0.7}


def make_rainfall_csv(seed: int = 7, first_year: int = 2005, last_year: int = 2026, last_complete_dekad_last_year: int = 32) -> str:
    """Synthetic dekadal rainfall (NOT CHIRPS). Deterministic given the seed."""
    rng = random.Random(seed)  # nosec B311 - synthetic fixture generator
    lines = ["place_id,year,dekad,rain_mm"]
    shape = {28: 14, 29: 18, 30: 24, 31: 22, 32: 20, 33: 18, 34: 16, 35: 14, 36: 12, 7: 20, 8: 24, 9: 30, 10: 36, 11: 40, 12: 36, 13: 28, 14: 20, 15: 14}
    for pid, scale in RAIN_PLACES.items():
        for y in range(first_year, last_year + 1):
            wet = rng.uniform(0.6, 1.5)
            if y == 2019 and pid in ("kisumu", "nairobi", "garissa"):
                wet = 2.0
            if y == 2026 and pid in ("turkana", "marsabit", "mandera", "wajir"):
                wet = 0.45  # dry season for the northern places in the synthetic series
            if y == 2026 and pid in ("kisumu", "nairobi"):
                wet = 1.5
            for dek, mean in shape.items():
                if y == last_year and dek > last_complete_dekad_last_year and dek >= 28:
                    continue
                if y == last_year and dek < 28:
                    mean = shape[dek]
                mm = max(0.0, rng.gammavariate(2.0, mean * scale * wet / 2.0))
                lines.append(f"{pid},{y},{dek},{mm:.1f}")
    return "\n".join(lines) + "\n"


def seed_rainfall(s: Session) -> int:
    rows = parse_rainfall_csv(make_rainfall_csv())
    load_rainfall(s, "SYNTHETIC-CHIRPS-STYLE", "synthetic-v1", rows)
    if not s.scalar(select(ReportedImpact.id)):
        imps = [
            ("kisumu", 2026, 30, "Flooded homes and a closed access road near the lake shore reported by the county (synthetic example).", "Synthetic example, not a real report"),
            ("garissa", 2019, 30, "River bank overtopping reported along the Tana (synthetic example).", "Synthetic example, not a real report"),
            ("kisumu", 2019, 30, "Crop damage in low-lying farms reported (synthetic example).", "Synthetic example, not a real report"),
            ("nairobi", 2026, 31, "Waterlogging on two main roads reported (synthetic example).", "Synthetic example, not a real report"),
        ]
        for pid, y, dek, d, c in imps:
            s.add(ReportedImpact(place_id=pid, year=y, dekad=dek, description=d, source_credit=c))
    s.flush()
    return len(rows)


def seed_forecasts(s: Session, clock: Clock) -> int:
    src = s.get(Source, "synthetic-forecast")
    if src is None:
        raise RuntimeError("src missing")
    now = clock.now()
    profiles = {"nairobi": "wet", "machakos": "wet", "kitui": "wet", "turkana": "hot", "marsabit": "hot", "mandera": "hot", "wajir": "hot"}
    n = 0
    for c in counties(s):
        pf = parse_openmeteo(make_forecast_json(c.lat, c.lon, now, profiles.get(c.id, "calm"), seed=hash_seed(c.id)))
        snap = store_forecast(s, src, c, pf, now)
        derive_guidance(s, src, c, snap, now)
        n += 1
    return n


def hash_seed(text: str) -> int:
    return sum(ord(ch) * (i + 1) for i, ch in enumerate(text))


def seed_observations(s: Session, clock: Clock) -> None:
    if s.scalar(select(Observation.id)):
        return
    now = clock.now()
    s.add_all([
        Observation(place_id="kisumu", kind="flooded_road", text="Water over the road near the Nyando bridge, matatus turning back (synthetic example).", status="unverified", created_at=now - timedelta(hours=3)),
        Observation(place_id="garissa", kind="river_level", text="River looks higher than last week at the ferry point (synthetic example).", status="reviewed", created_at=now - timedelta(hours=20), reviewed_at=now - timedelta(hours=18), review_note="Consistent with the official flood warning; still unofficial."),
    ])


def seed_accounts(s: Session, clock: Clock, password: str) -> dict[str, str]:
    """Create demo/test accounts with ONE shared password supplied by the caller (never hard-coded)."""
    now = clock.now()
    org = s.scalar(select(Organization).where(Organization.name == "Demo County Disaster Office"))
    if org is None:
        org = Organization(name="Demo County Disaster Office", kind="county", place_ids=["kisumu", "homa-bay", "kakamega", "bungoma"])
        s.add(org)
        s.flush()
    out: dict[str, str] = {}
    for email, role, org_id in [("admin@demo.invalid", Role.ADMIN, None), ("operator@demo.invalid", Role.OPERATOR, org.id),
                                ("observer@demo.invalid", Role.OBSERVER, None), ("user@demo.invalid", Role.USER, None)]:
        if s.scalar(select(User.id).where(User.email == email)) is None:
            s.add(User(email=email, password_hash=hash_password(password), role=role, org_id=org_id, created_at=now))
        out[role.value] = email
    s.flush()
    return out


def seed_demo(s: Session, clock: Clock, settings: Settings, *, demo_password: str | None = None) -> dict[str, int | str]:
    from .content import seed_content

    seed_places(s)
    seed_sources(s)
    seed_content(s)
    now = clock.now()
    seed_rainfall(s)
    seed_forecasts(s, clock)
    cap_src = s.get(Source, "synthetic-cap")
    if cap_src is None:
        raise RuntimeError("cap_src missing")
    cap_src.last_attempt_at = now
    accepted = 0
    for i, name in enumerate(CAP_FIXTURES):
        res = ingest_cap(s, cap_src, cap_fixture_text(name, now, sent_ago_h=2 + i * 0.5, onset_in_h=-1 if name != "heat_north" else 1), clock)
        accepted += int(res.accepted)
    cap_src.last_success_at = now
    for sid in ("synthetic-forecast", "synthetic-rainfall"):
        src = s.get(Source, sid)
        if src is None:
            raise RuntimeError("src missing")
        src.last_success_at = now
    seed_observations(s, clock)
    if demo_password:
        seed_accounts(s, clock, demo_password)
    return {"cap_accepted": accepted}


def write_demo_credentials(path: Path, password: str) -> None:
    path.write_text(json.dumps({"password": password, "accounts": ["admin@demo.invalid", "operator@demo.invalid", "observer@demo.invalid", "user@demo.invalid"]}))
    path.chmod(0o600)
