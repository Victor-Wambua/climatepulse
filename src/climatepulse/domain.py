"""Core domain vocabulary. The three provenance classes live here and nowhere else decides what is 'official'."""

from __future__ import annotations

import enum


class SourceClass(enum.StrEnum):
    OFFICIAL_WARNING = "official_warning"
    FORECAST_GUIDANCE = "forecast_guidance"
    COMMUNITY_OBSERVATION = "community_observation"


class Hazard(enum.StrEnum):
    RAIN = "rain"
    FLOOD = "flood"
    DROUGHT = "drought"
    HEAT = "heat"
    WIND = "wind"
    STORM = "storm"


HAZARD_LABEL = {
    Hazard.RAIN: "Heavy rain",
    Hazard.FLOOD: "Flood",
    Hazard.DROUGHT: "Drought / dry spell",
    Hazard.HEAT: "Extreme heat",
    Hazard.WIND: "Strong winds",
    Hazard.STORM: "Severe storm",
}
HAZARD_ICON = {h: f"i-{h.value}" for h in Hazard}

LEVEL_NAME = {0: "No warning", 1: "Be aware", 2: "Be prepared", 3: "Take action", 4: "Act now"}
LEVEL_NAME_SW_DRAFT = {0: "Hakuna onyo", 1: "Fahamu", 2: "Jitayarishe", 3: "Chukua hatua", 4: "Chukua hatua sasa"}

# Documented rule (design/information-architecture.md): CAP severity -> ClimatePulse level.
SEVERITY_LEVEL = {"Minor": 1, "Moderate": 2, "Severe": 3, "Extreme": 4}

# Keyword classification of CAP <event> text/codes into the six monitored hazards.
HAZARD_KEYWORDS: list[tuple[Hazard, tuple[str, ...]]] = [
    (Hazard.FLOOD, ("flood", "inundation")),
    (Hazard.RAIN, ("rain", "downpour", "precipitation")),
    (Hazard.DROUGHT, ("drought", "dry spell", "rainfall deficit")),
    (Hazard.HEAT, ("heat", "hot weather", "high temperature")),
    (Hazard.STORM, ("thunderstorm", "storm", "lightning", "hail", "cyclone")),
    (Hazard.WIND, ("wind", "gale", "large waves", "high waves", "gust")),
]


def classify_hazard(*texts: str) -> Hazard | None:
    blob = " ".join(t.lower() for t in texts if t)
    for hazard, words in HAZARD_KEYWORDS:
        if any(w in blob for w in words):
            return hazard
    return None


class Voice(enum.StrEnum):
    """Visual/wording voice. OFFICIAL is derived only through ``voice_for``."""

    OFFICIAL = "official"
    GUIDANCE = "guide"
    COMMUNITY = "comm"


def voice_for(source_class: SourceClass, *, has_accepted_cap: bool, source_is_official: bool) -> Voice:
    """The single function deciding whether something may be styled/worded as an official warning.

    Official requires ALL of: class official_warning, an accepted ingested CAP message, and an
    official-class source. Anything else can never yield Voice.OFFICIAL.
    """
    if source_class is SourceClass.OFFICIAL_WARNING and has_accepted_cap and source_is_official:
        return Voice.OFFICIAL
    if source_class is SourceClass.COMMUNITY_OBSERVATION:
        return Voice.COMMUNITY
    return Voice.GUIDANCE


class Role(enum.StrEnum):
    USER = "user"
    OBSERVER = "observer"
    OPERATOR = "operator"
    ADMIN = "admin"


class AlertClass(enum.StrEnum):
    OFFICIAL = "official"
    GUIDANCE_NOTICE = "guidance_notice"
    SYSTEM_TEST = "system_test"


ALERT_CLASS_LABEL = {
    AlertClass.OFFICIAL: "Official warning",
    AlertClass.GUIDANCE_NOTICE: "Forecast guidance digest (not an official warning)",
    AlertClass.SYSTEM_TEST: "Test message",
}


class DeliveryStatus(enum.StrEnum):
    QUEUED = "queued"
    SENT = "sent"
    DELIVERED = "delivered"
    FAILED = "failed"
    BOUNCED = "bounced"
    HELD = "held"
    SUPPRESSED = "suppressed"


class DataClass(enum.StrEnum):
    VERIFIED_LIVE = "verified live"
    VERIFIED_HISTORICAL = "verified historical"
    USER_SUBMITTED = "user-submitted"
    OFFICIALLY_PUBLISHED = "officially published"
    SYNTHETIC = "synthetic test data"
    MOCK_INTEGRATION = "mock integration"


class TermsStatus(enum.StrEnum):
    CONFIRMED = "confirmed"
    UNCONFIRMED = "unconfirmed"
    NON_COMMERCIAL_ONLY = "non_commercial_only"
    PUBLIC_DOMAIN = "public_domain"
    CC_BY = "cc_by"
    NOT_APPLICABLE = "not_applicable"
    SYNTHETIC = "synthetic"
