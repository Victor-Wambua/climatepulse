"""Schematic map geometry (not survey-grade; boundary data licence unverified). Ported from the approved design prototype."""

from __future__ import annotations

PX = lambda lon: (lon - 33.6) * 72  # noqa: E731
PY = lambda lat: (5.0 - lat) * 72  # noqa: E731

OUTLINE = [(33.95, 0.15), (34.0, 0.4), (34.27, 0.63), (34.55, 0.95), (35.0, 1.6), (34.6, 2.5), (34.4, 3.4), (33.99, 4.2), (34.4, 4.62), (35.9, 4.62),
           (36.85, 4.45), (37.6, 3.8), (38.1, 3.6), (39.05, 3.53), (39.8, 3.9), (40.8, 4.2), (41.9, 3.98), (41.2, 3.0), (41.0, 2.8), (41.0, -0.9),
           (41.55, -1.67), (40.9, -2.1), (40.2, -2.8), (39.9, -3.4), (39.5, -4.0), (39.2, -4.68), (38.6, -4.2), (37.7, -3.4), (37.2, -3.2),
           (36.8, -2.9), (36.0, -2.4), (35.1, -1.7), (34.05, -1.0), (33.95, -0.9)]
LAKE = [(33.95, 0.2), (34.25, 0.05), (34.7, -0.12), (34.95, -0.3), (34.6, -0.5), (34.1, -0.7), (33.95, -0.95), (33.8, -0.5)]
SEA = [(41.55, -1.67), (40.9, -2.1), (40.2, -2.8), (39.9, -3.4), (39.5, -4.0), (39.2, -4.68), (43, -5), (43, -1.67)]
LABELS = {"bungoma": (-16, -8, "end"), "kakamega": (-16, 6, "end"), "homa-bay": (-16, 14, "end"), "kisumu": (16, 16, "start"),
          "nairobi": (-16, 16, "end"), "machakos": (16, 4, "start"), "nyeri": (16, -6, "start"), "kilifi": (-16, 4, "end"),
          "mombasa": (-16, 4, "end"), "tana-river": (16, 6, "start")}


def pts(seq: list[tuple[float, float]]) -> str:
    return " ".join(f"{PX(x):.1f},{PY(y):.1f}" for x, y in seq)


def poly_pts(latlon_ring: list[list[float]]) -> str:
    return " ".join(f"{PX(p[1]):.1f},{PY(p[0]):.1f}" for p in latlon_ring)


def ellipse_for(lats: list[float], lons: list[float]) -> tuple[float, float, float, float]:
    cx, cy = PX(sum(lons) / len(lons)), PY(sum(lats) / len(lats))
    rx = max(30.0, (max(lons) - min(lons)) * 36 + 26)
    ry = max(24.0, (max(lats) - min(lats)) * 36 + 22)
    return cx, cy, rx, ry
