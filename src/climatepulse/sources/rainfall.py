"""Historical-rainfall adapter for CHIRPS-style CSV place summaries (dekadal totals).

Raster (GeoTIFF) reading is deliberately NOT implemented: no raster libraries are installed and the aim is a testable
foundation. A CHIRPS v3 raster-to-place-summary step would run outside the app and produce this CSV.
CSV columns: place_id,year,dekad,rain_mm   (dekad 1..36)
"""

from __future__ import annotations

import csv
import io

from sqlalchemy import delete
from sqlalchemy.orm import Session

from ..models import HistoricalRainfall


class RainfallError(ValueError):
    pass


def parse_rainfall_csv(text: str) -> list[tuple[str, int, int, float]]:
    rows = []
    rd = csv.DictReader(io.StringIO(text))
    if rd.fieldnames is None or {"place_id", "year", "dekad", "rain_mm"} - set(rd.fieldnames):
        raise RainfallError("CSV must have columns place_id,year,dekad,rain_mm")
    for i, r in enumerate(rd, start=2):
        try:
            year, dek, mm = int(r["year"]), int(r["dekad"]), float(r["rain_mm"])
        except (ValueError, TypeError) as exc:
            raise RainfallError(f"line {i}: bad number") from exc
        if not (1 <= dek <= 36) or mm < 0 or mm > 1500 or not (1900 <= year <= 2100):
            raise RainfallError(f"line {i}: value out of range")
        rows.append((r["place_id"].strip(), year, dek, mm))
    if not rows:
        raise RainfallError("no data rows")
    return rows


def load_rainfall(s: Session, dataset: str, version: str, rows: list[tuple[str, int, int, float]]) -> int:
    s.execute(delete(HistoricalRainfall).where(HistoricalRainfall.dataset == dataset, HistoricalRainfall.version == version))
    s.add_all(HistoricalRainfall(dataset=dataset, version=version, place_id=p, year=y, dekad=d, rain_mm=mm) for p, y, d, mm in rows)
    s.flush()
    return len(rows)
