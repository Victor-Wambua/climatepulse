import json
from datetime import UTC, datetime

import pytest
from sqlalchemy import select

from climatepulse.crypto import hash_password, totp_now, totp_verify, verify_password
from climatepulse.geo import haversine_km, match_places, point_in_polygon
from climatepulse.history import HistoryError, compute_comparison, to_csv, verdict_for
from climatepulse.models import HistoricalRainfall, HistoryComputation, Place, Risk, Source
from climatepulse.seed import make_forecast_json, make_rainfall_csv, seed_rainfall
from climatepulse.sources.forecast import (
    ForecastError,
    derive_guidance,
    indicative_level,
    parse_openmeteo,
    store_forecast,
)
from climatepulse.sources.rainfall import RainfallError, parse_rainfall_csv

D = dict(dataset="SYNTHETIC-CHIRPS-STYLE", version="synthetic-v1")


@pytest.fixture
def rain(base):
    seed_rainfall(base)
    base.commit()
    return base


def test_comparison_is_reproducible(rain, clock):
    a = compute_comparison(rain, place_id="kisumu", season="OND", year=2026, now=clock.now(), **D)
    b = compute_comparison(rain, place_id="kisumu", season="OND", year=2026, now=clock.now(), **D)
    assert a.checksum == b.checksum and a.inputs_hash == b.inputs_hash and a.series == b.series
    assert rain.query(HistoryComputation).count() == 1  # same computation recorded once
    assert len(a.checksum) == 64 and a.pct_of_baseline and a.verdict


def test_checksum_changes_with_parameters_and_data(rain, clock):
    a = compute_comparison(rain, place_id="kisumu", season="OND", year=2026, record=False, **D)
    assert compute_comparison(rain, place_id="kisumu", season="OND", year=2026, compare="2019", record=False, **D).checksum != a.checksum
    assert compute_comparison(rain, place_id="nairobi", season="OND", year=2026, record=False, **D).checksum != a.checksum
    row = rain.scalars(select(HistoricalRainfall).where(HistoricalRainfall.place_id == "kisumu", HistoricalRainfall.year == 2010)).first()
    row.rain_mm += 5
    rain.flush()
    assert compute_comparison(rain, place_id="kisumu", season="OND", year=2026, record=False, **D).inputs_hash != a.inputs_hash


def test_generated_fixture_is_deterministic():
    assert make_rainfall_csv() == make_rainfall_csv()
    assert make_rainfall_csv(seed=8) != make_rainfall_csv()


def test_in_progress_year_and_impacts(rain):
    a = compute_comparison(rain, place_id="kisumu", season="OND", year=2026, record=False, **D)
    assert a.series[-1] is None and a.params["through_dekad"] == 32
    assert any(i["dekad"] == 30 and i["data_class"] == "synthetic test data" for i in a.impacts)
    assert len(a.p10) == len(a.dekads) and all(lo <= hi for lo, hi in zip(a.p10, a.p90))


def test_errors(rain):
    with pytest.raises(HistoryError):
        compute_comparison(rain, place_id="lamu", season="OND", year=2026, record=False, **D)
    with pytest.raises(HistoryError):
        compute_comparison(rain, place_id="kisumu", season="XYZ", year=2026, record=False, **D)
    with pytest.raises(HistoryError):
        compute_comparison(rain, place_id="kisumu", season="OND", year=1999, record=False, **D)
    with pytest.raises(HistoryError):
        compute_comparison(rain, place_id="kisumu", season="OND", year=2026, compare="1950", record=False, **D)


def test_csv_and_verdicts(rain):
    r = compute_comparison(rain, place_id="garissa", season="OND", year=2019, record=False, **D)
    csv = to_csv(r)
    assert csv.startswith("dekad,observed_mm") and r.checksum in csv
    assert [verdict_for(x) for x in (None, 140, 120, 100, 80, 50)] == [
        "Not enough data to compare.", "much wetter than average", "wetter than average", "near average", "drier than average", "much drier than average"]


def test_rainfall_csv_validation():
    with pytest.raises(RainfallError):
        parse_rainfall_csv("a,b\n1,2")
    with pytest.raises(RainfallError):
        parse_rainfall_csv("place_id,year,dekad,rain_mm\nx,2020,40,1")
    with pytest.raises(RainfallError):
        parse_rainfall_csv("place_id,year,dekad,rain_mm\nx,2020,3,-1")
    with pytest.raises(RainfallError):
        parse_rainfall_csv("place_id,year,dekad,rain_mm\nx,2020,3,abc")
    assert parse_rainfall_csv("place_id,year,dekad,rain_mm\nx,2020,3,1.5") == [("x", 2020, 3, 1.5)]


def test_forecast_parse_and_guidance_thresholds(base, clock):
    j = make_forecast_json(-1.29, 36.8, clock.now(), "wet", 3)
    pf = parse_openmeteo(json.dumps(j))
    assert len(pf.daily) == 7 and pf.model_run_at.tzinfo is not None
    src = base.get(Source, "synthetic-forecast")
    snap = store_forecast(base, src, base.get(Place, "nairobi"), pf, clock.now())
    risks = derive_guidance(base, src, base.get(Place, "nairobi"), snap, clock.now())
    assert risks and all(r.source_class.value == "forecast_guidance" and not r.is_official and r.message_id is None for r in risks)
    assert derive_guidance(base, src, base.get(Place, "nairobi"), snap, clock.now()) == []  # idempotent
    assert src.last_success_at == clock.now()


def test_indicative_levels_and_cap():
    th = (20.0, 40.0, 80.0)
    assert [indicative_level(v, th) for v in (None, 5, 20, 45, 300)] == [0, 0, 1, 2, 3]


def test_forecast_shape_errors_and_guidance_needs_guidance_source(base, clock):
    for bad in ('{"nope":1}', "not json", '{"latitude":1,"longitude":1,"daily":{"time":["2026-01-01"],"temperature_2m_max":["hot"],"temperature_2m_min":[1],"precipitation_sum":[1]}}'):
        with pytest.raises(ForecastError):
            parse_openmeteo(bad)
    snap = store_forecast(base, base.get(Source, "synthetic-forecast"), base.get(Place, "nairobi"),
                          parse_openmeteo(make_forecast_json(0, 0, clock.now(), "calm", 1)), clock.now())
    with pytest.raises(ValueError):
        derive_guidance(base, base.get(Source, "synthetic-cap"), base.get(Place, "nairobi"), snap, clock.now())


def test_geo():
    ring = [(0, 0), (0, 2), (2, 2), (2, 0), (0, 0)]
    assert point_in_polygon((1, 1), ring) and point_in_polygon((0, 1), ring) and not point_in_polygon((3, 1), ring)
    assert 110 < haversine_km((0, 0), (1, 0)) < 112


def test_match_places_by_circle_geocode_and_name(base):
    ids, notes = match_places(base, {"circles": [{"lat": -1.29, "lon": 36.82, "radius_km": 20}]})
    assert ids == ["nairobi"] and notes
    assert match_places(base, {"geocodes": [{"name": "x", "value": "Kisumu"}]})[0] == ["kisumu"]
    assert match_places(base, {"area_desc": ["Parts of Homa Bay and Tana River"]})[0] == ["homa-bay", "tana-river"]
    assert match_places(base, {}) == ([], [])


def test_totp_rfc6238_vectors_and_window():
    secret = "GEZDGNBVGY3TQOJQGEZDGNBVGY3TQOJQ"  # RFC 6238 SHA-1 test key "12345678901234567890"
    assert totp_now(secret, at=59)[-6:] == "287082"
    assert totp_now(secret, at=1111111109) == "081804"
    assert totp_verify(secret, "287082", at=59) and totp_verify(secret, "287082", at=80) and not totp_verify(secret, "287082", at=200)
    assert not totp_verify(secret, "abcdef", at=59) and not totp_verify(secret, "", at=59)


def test_password_hash():
    h = hash_password("Correct-Horse-9-battery")
    assert verify_password("Correct-Horse-9-battery", h) and not verify_password("wrong", h) and not verify_password("x", "garbage")
    assert hash_password("a") != hash_password("a")
    _ = (UTC, datetime, Risk)
