"""Demonstration gazetteer: 20 counties (approximate reference points) and subcounties for six of them.

Labelled synthetic/approximate: points are NOT administrative boundaries. Authoritative county/subcounty boundary
data (licence verified) is an outstanding dependency (docs/DATA-SOURCES.md).
"""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from .models import Place

# id, name, lat, lon, region, subcounties, station_km, subcounty gap notes
COUNTIES: list[tuple[str, str, float, float, str, list[str], int]] = [
    ("nairobi", "Nairobi", -1.29, 36.82, "Central", ["Westlands", "Kasarani", "Embakasi East", "Kibra", "Starehe", "Langata"], 5),
    ("mombasa", "Mombasa", -4.05, 39.67, "Coast", ["Mvita", "Nyali", "Likoni", "Changamwe"], 4),
    ("kisumu", "Kisumu", -0.09, 34.76, "Western", ["Kisumu East", "Kisumu West", "Nyando", "Muhoroni", "Seme", "Nyakach"], 6),
    ("nakuru", "Nakuru", -0.30, 36.07, "Rift Valley", [], 12),
    ("uasin-gishu", "Uasin Gishu", 0.52, 35.27, "Rift Valley", [], 9),
    ("garissa", "Garissa", -0.45, 39.65, "North Eastern", ["Garissa Township", "Balambala", "Dadaab", "Fafi", "Ijara", "Lagdera"], 7),
    ("turkana", "Turkana", 3.12, 35.60, "Northern", [], 25),
    ("marsabit", "Marsabit", 2.33, 37.99, "Northern", [], 30),
    ("mandera", "Mandera", 3.94, 41.86, "North Eastern", [], 40),
    ("wajir", "Wajir", 1.75, 40.06, "North Eastern", [], 35),
    ("kitui", "Kitui", -1.37, 38.01, "Eastern", [], 15),
    ("machakos", "Machakos", -1.52, 37.26, "Eastern", [], 10),
    ("kilifi", "Kilifi", -3.63, 39.85, "Coast", [], 11),
    ("kakamega", "Kakamega", 0.28, 34.75, "Western", [], 10),
    ("bungoma", "Bungoma", 0.57, 34.56, "Western", [], 14),
    ("homa-bay", "Homa Bay", -0.53, 34.46, "Lake Victoria", [], 16),
    ("nyeri", "Nyeri", -0.42, 36.95, "Central", [], 8),
    ("narok", "Narok", -1.08, 35.87, "Rift Valley", [], 20),
    ("tana-river", "Tana River", -1.50, 40.03, "Coast", [], 48),
    ("lamu", "Lamu", -2.27, 40.90, "Coast", [], 18),
]
GAP_SUBS = {"Fafi": 72, "Dadaab": 65, "Lagdera": 58}  # km to nearest station (synthetic demonstration values)


def slug(s: str) -> str:
    return s.lower().replace(" ", "-")


def seed_places(s: Session) -> int:
    n = 0
    for cid, name, lat, lon, region, subs, km in COUNTIES:
        if s.get(Place, cid) is None:
            s.add(Place(id=cid, name=name, kind="county", lat=lat, lon=lon, region=region, station_km=km))
            n += 1
        for i, sub in enumerate(subs):
            sid = f"{cid}:{slug(sub)}"
            if s.get(Place, sid) is None:
                # subcounty points are the county point offset deterministically: synthetic, not real centroids
                s.add(
                    Place(
                        id=sid, name=sub, kind="subcounty", parent_id=cid,
                        lat=round(lat + 0.04 * ((i % 3) - 1), 4), lon=round(lon + 0.04 * ((i // 3) - 0.5), 4),
                        region=region, station_km=GAP_SUBS.get(sub, km),
                        gap_note=(
                            f"Nearest observing station is about {GAP_SUBS[sub]} km away; subcounty detail is less reliable."
                            if sub in GAP_SUBS else ""
                        ),
                    )
                )
                n += 1
    s.flush()
    return n


def counties(s: Session) -> list[Place]:
    return list(s.scalars(select(Place).where(Place.kind == "county").order_by(Place.name)))
