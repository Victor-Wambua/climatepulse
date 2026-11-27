"""Default source catalogue: licence/terms status, attribution text, stale thresholds and on/off switches.

Defaults: synthetic fixtures ON; every live provider OFF. Terms statuses reflect what the design research read
(design/product-brief.md section 2.3): nothing here is a licence grant.
"""

from __future__ import annotations

from typing import Any

from sqlalchemy.orm import Session

from ..domain import SourceClass, TermsStatus
from ..models import Source

SYNTHETIC_SENDER = "example-issuer@climatepulse.invalid"

DEFAULT_SOURCES: list[dict[str, Any]] = [
    dict(id="synthetic-cap", name="Synthetic CAP fixtures (example issuer)", short="Synthetic CAP", source_class=SourceClass.OFFICIAL_WARNING,
         adapter="cap", url="", cadence="Manual fixture ingestion", max_age_minutes=60, enabled=True, is_synthetic=True,
         terms_status=TermsStatus.SYNTHETIC, terms_note="Authored test messages from a fictional issuer; not real warnings.",
         attribution="Synthetic demonstration data (example issuer, not a real authority)", data_class="synthetic test data",
         allowed_senders=[SYNTHETIC_SENDER]),
    dict(id="kmd-cap", name="Kenya Meteorological Department: CAP alerts (RSS feed)", short="KMD CAP", source_class=SourceClass.OFFICIAL_WARNING,
         adapter="cap", url="https://meteo.go.ke/api/cap/rss.xml", cadence="As issued; poll no faster than every 10 minutes", max_age_minutes=60,
         enabled=False, is_synthetic=False, terms_status=TermsStatus.UNCONFIRMED,
         terms_note='Feed metadata says "public domain" but no KMD terms page was found; redistribution/commercial use is UNCONFIRMED. '
                    "Written KMD confirmation is an outstanding external dependency. The allow-list is empty until KMD's real sender "
                    "identifiers are confirmed, so every message is rejected by default.",
         attribution="Source: Kenya Meteorological Department (meteo.go.ke). ClimatePulse summaries; the issuer's original governs.",
         data_class="officially published", allowed_senders=[], min_fetch_interval_s=600),
    dict(id="synthetic-forecast", name="Synthetic forecast fixtures (Open-Meteo-shaped JSON)", short="Synthetic forecast",
         source_class=SourceClass.FORECAST_GUIDANCE, adapter="forecast", cadence="Manual fixture ingestion", max_age_minutes=720,
         enabled=True, is_synthetic=True, terms_status=TermsStatus.SYNTHETIC, terms_note="Authored fixture; no provider data.",
         attribution="Synthetic demonstration data (not real weather)", data_class="mock integration"),
    dict(id="open-meteo", name="Open-Meteo model forecast", short="Open-Meteo", source_class=SourceClass.FORECAST_GUIDANCE, adapter="forecast",
         url="https://api.open-meteo.com/v1/forecast", cadence="Model runs several times a day; fetch hourly at most", max_age_minutes=720,
         enabled=False, terms_status=TermsStatus.NON_COMMERCIAL_ONLY,
         terms_note="Free API is non-commercial only (no subscription apps); commercial use needs a paid plan (not purchased: cost-approval item). "
                    "Data CC BY 4.0. Upstream model licences not read.",
         attribution="Weather data by Open-Meteo.com (CC BY 4.0)", data_class="verified live", min_fetch_interval_s=3600),
    dict(id="synthetic-rainfall", name="Synthetic CHIRPS-style rainfall fixture", short="Synthetic rainfall", source_class=SourceClass.FORECAST_GUIDANCE,
         adapter="rainfall", cadence="Static fixture", max_age_minutes=60 * 24 * 365, enabled=True, is_synthetic=True,
         terms_status=TermsStatus.SYNTHETIC, terms_note="Generated with a seeded random generator; not CHIRPS data.",
         attribution="Synthetic demonstration data (not CHIRPS)", data_class="synthetic test data"),
    dict(id="chirps", name="CHIRPS v3 rainfall (UCSB Climate Hazards Center)", short="CHIRPS", source_class=SourceClass.FORECAST_GUIDANCE,
         adapter="rainfall", url="https://www.chc.ucsb.edu/data/chirps", cadence="Pentad/dekad summaries", max_age_minutes=60 * 24 * 10,
         enabled=False, terms_status=TermsStatus.PUBLIC_DOMAIN,
         terms_note="Public domain per the CHC page read in design. Target v3: v2 production ends after December 2026. "
                    "GeoTIFF reading is not implemented (no raster libraries): CSV place summaries only.",
         attribution="Rainfall estimates: CHIRPS, Climate Hazards Center, UC Santa Barbara", data_class="verified historical"),
    dict(id="community", name="Community observations", short="Community", source_class=SourceClass.COMMUNITY_OBSERVATION, adapter="community",
         cadence="User-submitted", max_age_minutes=60 * 48, enabled=True, terms_status=TermsStatus.NOT_APPLICABLE,
         terms_note="User-submitted; unverified until reviewed by a moderator.", attribution="Community members (unverified)",
         data_class="user-submitted"),
]


def seed_sources(s: Session, *, now=None) -> int:  # type: ignore[no-untyped-def]
    n = 0
    for d in DEFAULT_SOURCES:
        if s.get(Source, d["id"]) is None:
            s.add(Source(**d))
            n += 1
    s.flush()
    return n
