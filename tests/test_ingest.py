import pytest
from sqlalchemy import select

from climatepulse.domain import SourceClass
from climatepulse.ingest import ingest_cap
from climatepulse.models import IngestedMessage, Risk, Source
from conftest import cap_text


@pytest.fixture
def src(base):
    return base.get(Source, "synthetic-cap")


def test_accepts_valid_message_and_maps_level(base, src, clock):
    r = ingest_cap(base, src, cap_text("flood_tana", clock), clock)
    assert r.accepted and r.risk is not None
    assert r.risk.level == 3 and r.risk.source_class is SourceClass.OFFICIAL_WARNING and r.risk.is_official
    assert set(r.risk.place_ids) == {"tana-river", "garissa"}
    assert all(c["ok"] for c in r.message.checks) and len(r.message.checks) == 8
    assert r.risk.is_synthetic and r.risk.data_class == "synthetic test data"


@pytest.mark.parametrize("name,sev,lvl", [("wind_coast", "Minor", 1), ("rain_west", "Moderate", 2), ("flood_tana", "Severe", 3), ("flood_tana_update", "Extreme", 4)])
def test_severity_to_level_rule(base, src, clock, name, sev, lvl):
    r = ingest_cap(base, src, cap_text(name, clock), clock)
    assert r.accepted and r.risk.severity == sev and r.risk.level == lvl


def test_rejects_exercise(base, src, clock):
    r = ingest_cap(base, src, cap_text("exercise_reject", clock), clock)
    assert not r.accepted and "status_not_actual" in r.reasons and r.risk is None
    assert base.scalar(select(Risk.id)) is None
    assert base.scalar(select(IngestedMessage.id)) is not None  # rejection is logged for operators


def test_rejects_unknown_sender(base, src, clock):
    x = cap_text("rain_west", clock).replace("example-issuer@climatepulse.invalid", "evil@attacker.invalid")
    r = ingest_cap(base, src, x, clock)
    assert not r.accepted and "sender_not_allowed" in r.reasons


def test_kmd_source_rejects_everything_by_default(base, clock):
    kmd = base.get(Source, "kmd-cap")
    r = ingest_cap(base, kmd, cap_text("rain_west", clock), clock)
    assert not r.accepted and "source_not_official_cap" in r.reasons and "sender_not_allowed" in r.reasons


def test_rejects_expired(base, src, clock):
    r = ingest_cap(base, src, cap_text("rain_west", clock, lasts_h=-1, sent_ago_h=5, onset_in_h=-4), clock)
    assert not r.accepted and "expired" in r.reasons


def test_rejects_future_dated(base, src, clock):
    r = ingest_cap(base, src, cap_text("rain_west", clock, sent_ago_h=-3), clock)
    assert not r.accepted and "future_dated" in r.reasons


def test_rejects_duplicate(base, src, clock):
    x = cap_text("rain_west", clock)
    assert ingest_cap(base, src, x, clock).accepted
    r2 = ingest_cap(base, src, x, clock)
    assert not r2.accepted and "duplicate" in r2.reasons


def test_rejects_unresolved_area_unknown_severity_and_hazard(base, src, clock):
    x = cap_text("rain_west", clock)
    far = x.replace("-0.8,34.2 -0.8,35.0 0.8,35.0 0.8,34.2 -0.8,34.2", "40.0,10.0 40.0,11.0 41.0,11.0 41.0,10.0 40.0,10.0").replace("Kisumu, Homa Bay, Kakamega, Bungoma", "Atlantis")
    assert "area_unresolved" in ingest_cap(base, src, far, clock).reasons
    assert "severity_unknown" in ingest_cap(base, src, x.replace("Moderate", "Unknown").replace("SYN-RAIN-WEST-1", "X1"), clock).reasons
    r = ingest_cap(base, src, x.replace("Heavy rainfall", "Volcanic ash").replace("rainfall", "ash").replace("SYN-RAIN-WEST-1", "X2"), clock)
    assert "hazard_unrecognised" in r.reasons


def test_rejects_malformed_and_oversize(base, src, clock):
    assert "xml_invalid" in ingest_cap(base, src, "<alert", clock).reasons
    assert "too_large" in ingest_cap(base, src, "<a>" + "x" * 300000 + "</a>", clock).reasons


def test_rejects_disabled_source(base, src, clock):
    src.enabled = False
    assert "source_not_official_cap" in ingest_cap(base, src, cap_text("rain_west", clock), clock).reasons


def test_update_supersedes_original(base, src, clock):
    a = ingest_cap(base, src, cap_text("flood_tana", clock), clock).risk
    b = ingest_cap(base, src, cap_text("flood_tana_update", clock), clock)
    assert b.accepted and b.risk.level == 4
    base.refresh(a)
    assert a.superseded_by_id == b.risk.id


def test_cancel_marks_risk_cancelled(base, src, clock):
    a = ingest_cap(base, src, cap_text("rain_west", clock), clock).risk
    cancel = cap_text("flood_tana_update", clock).replace("SYN-FLOOD-TANA-1", "SYN-RAIN-WEST-1").replace("SYN-FLOOD-TANA-2", "SYN-CANCEL-1").replace(
        "<msgType>Update</msgType>", "<msgType>Cancel</msgType>")
    r = ingest_cap(base, src, cancel, clock)
    assert r.accepted and r.risk is None
    base.refresh(a)
    assert a.cancelled
