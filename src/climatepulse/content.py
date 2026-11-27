"""Reviewed guidance library and emergency-contact seed.

Every entry carries citation, reviewer and review date. Entries WITHOUT a named reviewer are 'draft' and are displayed as draft.
No entry here claims review: reviewers are an outstanding dependency (named authority: NDOC / Kenya Red Cross / county), so all
seed entries are DRAFT. Emergency numbers are NOT seeded as verified: see ``CONTACT_SEED`` (placeholders flagged unverified).
"""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from .models import EmergencyContact, GuidanceItem

# (hazard, sector, text, citation) - all DRAFT pending authoritative review. Citations name the *kind* of source to be cited on review.
GUIDANCE_SEED: list[tuple[str, str, str, str]] = [
    ("flood", "all", "Move to higher ground early if you live on a floodplain; never walk or drive through floodwater.", "To cite on review: Kenya Red Cross / NDOC flood safety guidance"),
    ("flood", "all", "Prepare a go-bag with documents, water, medicines, torch and phone charger.", "To cite on review: IFRC household preparedness checklist"),
    ("rain", "all", "Avoid crossing flowing water; check routes and bridges before travelling.", "To cite on review: KMD / NDOC public advisory text"),
    ("rain", "farmer", "Open field drainage channels and protect seed and harvested grain from wetting.", "To cite on review: county agriculture extension guidance"),
    ("rain", "school", "Move outdoor activities indoors during heavy rain; keep children at school until flood water recedes.", "To cite on review: Ministry of Education safety guidance"),
    ("drought", "farmer", "Plan water and fodder for animals; check official drought bulletins before planting.", "To cite on review: NDMA drought early-warning bulletins"),
    ("heat", "all", "Drink water regularly; avoid heavy work in the hottest hours; never leave children in parked vehicles.", "To cite on review: WHO / Ministry of Health heat advice"),
    ("wind", "all", "Secure loose items and roofing; stay away from trees and hoardings; do not launch small boats.", "To cite on review: KMD marine and wind advisories"),
    ("storm", "all", "Shelter in a building or hard-topped vehicle during lightning; avoid open fields and lone trees.", "To cite on review: KMD / WMO lightning safety guidance"),
]
# Emergency contacts: NOT seeded with numbers. A contact row requires a named official source to become 'verified'.
CONTACT_SEED: list[tuple[str, str, str]] = [
    ("National Disaster Operations Centre (NDOC)", "(number to be confirmed from an official source)", "National"),
    ("Kenya Red Cross Society", "(number to be confirmed from an official source)", "National"),
    ("County disaster management office", "(number to be confirmed from the county's official channel)", "County"),
]


def seed_content(s: Session) -> int:
    n = 0
    if not s.scalar(select(GuidanceItem.id)):
        for hz, sec, text, cit in GUIDANCE_SEED:
            s.add(GuidanceItem(hazard=hz, sector=sec, text=text, citation=cit, status="draft"))
            n += 1
    if not s.scalar(select(EmergencyContact.id)):
        for name, number, scope in CONTACT_SEED:
            s.add(EmergencyContact(name=name, number=number, scope=scope, verified=False, status="draft"))
            n += 1
    s.flush()
    return n


def precautions_for(s: Session, hazard: str, sector: str | None) -> list[GuidanceItem]:
    q = select(GuidanceItem).where(GuidanceItem.hazard == hazard, GuidanceItem.sector.in_(["all", sector or "all"])).order_by(GuidanceItem.sector, GuidanceItem.id)
    return list(s.scalars(q))
