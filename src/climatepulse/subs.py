"""Subscription creation/validation shared by the web form and the notification API."""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from sqlalchemy.orm import Session

from .clock import Clock
from .crypto import hash_token, token_urlsafe
from .domain import Hazard
from .models import Place, Subscription

EMAIL = re.compile(r"^[^@\s]{1,64}@[^@\s]{1,190}\.[^@\s]{2,}$")
KE_MOBILE = re.compile(r"^\+254[17]\d{8}$")


@dataclass
class SubInput:
    place_id: str
    hazards: list[str]
    min_level: int = 1
    channels: list[str] = field(default_factory=list)
    email: str = ""
    phone: str = ""
    language: str = "en"
    digest_optin: bool = False
    quiet_start: int | None = None
    quiet_end: int | None = None
    consent: bool = False
    user_id: int | None = None


def validate(db: Session, i: SubInput) -> dict[str, str]:
    e: dict[str, str] = {}
    p = db.get(Place, i.place_id)
    if p is None:
        e["place"] = "Choose a county (and optionally a subcounty)."
    valid_h = {h.value for h in Hazard}
    if not i.hazards or any(h not in valid_h for h in i.hazards):
        e["hazards"] = "Choose at least one hazard."
    if i.min_level not in (1, 2, 3, 4):
        e["min_level"] = "Minimum level must be 1 to 4."
    if not i.channels or any(c not in ("email", "sms") for c in i.channels):
        e["channels"] = "Choose at least one way to be alerted."
    if "email" in i.channels and not EMAIL.match(i.email or ""):
        e["email"] = "Enter a valid email address."
    if "sms" in i.channels and not KE_MOBILE.match(i.phone or ""):
        e["phone"] = "Enter a Kenyan mobile number like +254712345678."
    if i.language not in ("en", "sw"):
        e["language"] = "Unsupported language."
    for name, v in (("quiet_start", i.quiet_start), ("quiet_end", i.quiet_end)):
        if v is not None and not (0 <= v <= 23):
            e[name] = "Hour must be 0 to 23."
    if not i.consent:
        e["consent"] = "Please confirm you agree to receive these alerts."
    return e


def create_subscription(db: Session, clock: Clock, i: SubInput, secret_key: str) -> tuple[Subscription | None, str, dict[str, str]]:
    errors = validate(db, i)
    if errors:
        return None, "", errors
    token = token_urlsafe(24)
    sub = Subscription(
        user_id=i.user_id, place_id=i.place_id, email=i.email.strip().lower() if "email" in i.channels else None,
        phone=i.phone if "sms" in i.channels else None, hazards=sorted(set(i.hazards)), min_level=i.min_level, channels=sorted(set(i.channels)),
        language=i.language, digest_optin=i.digest_optin, quiet_start=i.quiet_start, quiet_end=i.quiet_end, consent_at=clock.now(),
        manage_token_hash=hash_token(token, secret_key), created_at=clock.now(),
    )
    db.add(sub)
    db.flush()
    return sub, token, {}
