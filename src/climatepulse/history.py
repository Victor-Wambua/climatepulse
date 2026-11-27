"""Historical intelligence: compare season-to-date rainfall with a baseline, deterministically.

Reproducibility rule: result_checksum = sha256(canonical JSON of {method_version, params, series, baseline}).
Same stored data + same parameters => same checksum, always. The computation is recorded in ``history_computations``.
"""

from __future__ import annotations

import json
import statistics
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from .crypto import sha256_hex
from .models import HistoricalRainfall, HistoryComputation, ReportedImpact

METHOD_VERSION = "rain-compare-v1"
SEASONS = {  # dekad ranges (1..36). Kenya's short rains: October-December; long rains: March-May.
    "OND": (28, 36),
    "MAM": (7, 15),
}


class HistoryError(ValueError):
    pass


@dataclass
class HistoryResult:
    params: dict[str, Any]
    dataset: str
    version: str
    dekads: list[int]
    series: list[float | None]
    baseline: list[float]
    p10: list[float]
    p90: list[float]
    season_total: float
    baseline_total: float
    pct_of_baseline: float | None
    verdict: str
    impacts: list[dict[str, Any]]
    inputs_hash: str
    checksum: str
    n_baseline_years: int
    notes: list[str] = field(default_factory=list)


def _percentile(vals: list[float], p: float) -> float:
    xs = sorted(vals)
    if not xs:
        return 0.0
    k = (len(xs) - 1) * p
    lo = int(k)
    hi = min(lo + 1, len(xs) - 1)
    return xs[lo] + (xs[hi] - xs[lo]) * (k - lo)


def verdict_for(pct: float | None) -> str:
    if pct is None:
        return "Not enough data to compare."
    if pct >= 130:
        return "much wetter than average"
    if pct >= 110:
        return "wetter than average"
    if pct > 90:
        return "near average"
    if pct > 70:
        return "drier than average"
    return "much drier than average"


def compute_comparison(s: Session, *, dataset: str, version: str, place_id: str, season: str, year: int,
                       compare: str = "average", through_dekad: int | None = None, record: bool = True,
                       now: datetime | None = None) -> HistoryResult:
    """compare: 'average' (mean of all other years in the dataset) or a four-digit comparison year."""
    if season not in SEASONS:
        raise HistoryError("unknown season")
    d0, d1 = SEASONS[season]
    rows = list(s.scalars(select(HistoricalRainfall).where(
        HistoricalRainfall.dataset == dataset, HistoricalRainfall.version == version, HistoricalRainfall.place_id == place_id,
        HistoricalRainfall.dekad >= d0, HistoricalRainfall.dekad <= d1).order_by(HistoricalRainfall.year, HistoricalRainfall.dekad)))
    if not rows:
        raise HistoryError("no rainfall data for this place/dataset")
    by_year: dict[int, dict[int, float]] = {}
    for r in rows:
        by_year.setdefault(r.year, {})[r.dekad] = r.rain_mm
    if year not in by_year:
        raise HistoryError("no data for the requested year")
    dekads = list(range(d0, d1 + 1))
    last_obs = max(by_year[year])
    cutoff = min(through_dekad or last_obs, last_obs)
    series: list[float | None] = [round(by_year[year].get(d), 1) if (d in by_year[year] and d <= cutoff) else None for d in dekads]
    notes: list[str] = []
    if compare == "average":
        base_years = sorted(y for y in by_year if y != year and len(by_year[y]) == len(dekads))
        if len(base_years) < 5:
            raise HistoryError("fewer than 5 complete baseline years")
        baseline = [round(statistics.fmean(by_year[y][d] for y in base_years), 1) for d in dekads]
        p10 = [round(_percentile([by_year[y][d] for y in base_years], 0.10), 1) for d in dekads]
        p90 = [round(_percentile([by_year[y][d] for y in base_years], 0.90), 1) for d in dekads]
        base_label = f"{base_years[0]}-{base_years[-1]} mean ({len(base_years)} years)"
    else:
        cy = int(compare)
        if cy not in by_year or len(by_year[cy]) != len(dekads):
            raise HistoryError("comparison year not available or incomplete")
        base_years = [cy]
        baseline = [round(by_year[cy][d], 1) for d in dekads]
        p10, p90 = baseline[:], baseline[:]
        base_label = f"{cy}"
        notes.append("Single-year comparison: no percentile band.")
    total = round(sum(v for v in series if v is not None), 1)
    base_total = round(sum(b for v, b in zip(series, baseline, strict=True) if v is not None), 1)
    pct = round(100 * total / base_total, 1) if base_total > 0 else None
    params = {"place_id": place_id, "season": season, "year": year, "compare": compare, "through_dekad": cutoff, "dataset": dataset, "version": version}
    inputs_hash = sha256_hex(json.dumps({"params": params, "rows": [[r.year, r.dekad, r.rain_mm] for r in rows]}, sort_keys=True))
    canon = json.dumps({"method": METHOD_VERSION, "params": params, "series": series, "baseline": baseline, "p10": p10, "p90": p90},
                       sort_keys=True, separators=(",", ":"))
    checksum = sha256_hex(canon)
    impacts = []
    for imp in s.scalars(select(ReportedImpact).where(ReportedImpact.place_id == place_id, ReportedImpact.year == year,
                                                      ReportedImpact.dekad >= d0, ReportedImpact.dekad <= d1).order_by(ReportedImpact.dekad)):
        i = imp.dekad - d0
        obs, base = series[i], baseline[i]
        impacts.append({"dekad": imp.dekad, "description": imp.description, "source_credit": imp.source_credit, "data_class": imp.data_class,
                        "dekad_rain_mm": obs, "dekad_baseline_mm": base,
                        "dekad_pct": round(100 * obs / base) if (obs is not None and base) else None})
    res = HistoryResult(params, dataset, version, dekads, series, baseline, p10, p90, total, base_total, pct, verdict_for(pct), impacts,
                        inputs_hash, checksum, len(base_years), notes + [f"Baseline: {base_label}."])
    if record and now is not None:
        if not s.scalar(select(HistoryComputation.id).where(HistoryComputation.result_checksum == checksum)):
            s.add(HistoryComputation(created_at=now, method_version=METHOD_VERSION, params=params, inputs_hash=inputs_hash, result_checksum=checksum))
            s.flush()
    return res


def to_csv(res: HistoryResult) -> str:
    lines = ["dekad,observed_mm,baseline_mm,p10_mm,p90_mm"]
    for i, d in enumerate(res.dekads):
        v = "" if res.series[i] is None else res.series[i]
        lines.append(f"{d},{v},{res.baseline[i]},{res.p10[i]},{res.p90[i]}")
    lines.append(f"# dataset={res.dataset} version={res.version} method={METHOD_VERSION} checksum={res.checksum}")
    return "\n".join(lines) + "\n"
