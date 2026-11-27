"""Geometry helpers: point-in-polygon and CAP circle tests, and CAP area -> place matching."""

from __future__ import annotations

import math
import re
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from .models import Place

Point = tuple[float, float]  # (lat, lon)


def point_in_polygon(pt: Point, ring: list[Point]) -> bool:
    """Ray casting on (lat, lon). Boundary points count as inside."""
    y, x = pt
    inside = False
    n = len(ring)
    for i in range(n):
        y1, x1 = ring[i]
        y2, x2 = ring[(i + 1) % n]
        # on-edge test
        if _on_segment(pt, (y1, x1), (y2, x2)):
            return True
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
            inside = not inside
    return inside


def _on_segment(p: Point, a: Point, b: Point, eps: float = 1e-9) -> bool:
    cross = (p[0] - a[0]) * (b[1] - a[1]) - (p[1] - a[1]) * (b[0] - a[0])
    if abs(cross) > eps:
        return False
    return min(a[0], b[0]) - eps <= p[0] <= max(a[0], b[0]) + eps and min(a[1], b[1]) - eps <= p[1] <= max(a[1], b[1]) + eps


def haversine_km(a: Point, b: Point) -> float:
    r = 6371.0088
    la1, lo1, la2, lo2 = map(math.radians, (a[0], a[1], b[0], b[1]))
    h = math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2
    return 2 * r * math.asin(math.sqrt(h))


def match_places(s: Session, geometry: dict[str, Any]) -> tuple[list[str], list[str]]:
    """Return (matched county ids, notes). Matching uses county reference points (NOT boundaries), so edges are approximate.

    Sources of evidence: CAP polygons, CAP circles, geocodes whose value equals a place id/name, and county names in areaDesc.
    """
    counties = list(s.scalars(select(Place).where(Place.kind == "county")))
    matched: dict[str, str] = {}
    for ring in geometry.get("polygons", []):
        for c in counties:
            if point_in_polygon((c.lat, c.lon), [(p[0], p[1]) for p in ring]):
                matched[c.id] = "polygon"
    for circ in geometry.get("circles", []):
        for c in counties:
            if haversine_km((c.lat, c.lon), (circ["lat"], circ["lon"])) <= circ["radius_km"]:
                matched.setdefault(c.id, "circle")
    for gc in geometry.get("geocodes", []):
        v = str(gc.get("value", "")).strip().lower()
        for c in counties:
            if v in (c.id, c.name.lower()):
                matched.setdefault(c.id, "geocode")
    for desc in geometry.get("area_desc", []):
        low = desc.lower()
        for c in counties:
            if re.search(rf"\b{re.escape(c.name.lower())}\b", low):
                matched.setdefault(c.id, "areaDesc")
    notes = []
    if matched:
        notes.append("Counties matched by reference point or name, not by administrative boundary: edges are approximate.")
    return sorted(matched), notes
