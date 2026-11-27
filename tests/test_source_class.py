"""Non-official classes can never be rendered or alerted as official."""
import itertools
from datetime import timedelta

import pytest
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from climatepulse.alerts import generate_official_alerts, render_alert_text
from climatepulse.domain import AlertClass, Hazard, SourceClass, Voice, voice_for
from climatepulse.ingest import ingest_cap
from climatepulse.models import Alert, Risk, Source
from conftest import cap_text


@pytest.mark.parametrize("sc,cap,off", list(itertools.product(SourceClass, [True, False], [True, False])))
def test_voice_matrix(sc, cap, off):
    v = voice_for(sc, has_accepted_cap=cap, source_is_official=off)
    assert (v is Voice.OFFICIAL) == (sc is SourceClass.OFFICIAL_WARNING and cap and off)


def _risk(src, **kw):
    now = kw.pop("now")
    d = dict(ref="r1", source_class=SourceClass.FORECAST_GUIDANCE, source_id=src, hazard=Hazard.RAIN, level=2, title="t", published_at=now,
             valid_from=now, valid_to=now + timedelta(hours=5), place_ids=["nairobi"])
    d.update(kw)
    return Risk(**d)


def test_cannot_create_official_risk_without_accepted_cap(base, clock):
    base.add(_risk("synthetic-cap", now=clock.now(), source_class=SourceClass.OFFICIAL_WARNING))
    with pytest.raises((IntegrityError, ValueError)):
        base.flush()


def test_cannot_create_guidance_risk_on_official_source(base, clock):
    base.add(_risk("synthetic-cap", now=clock.now()))
    with pytest.raises(ValueError):
        base.flush()


def test_official_risk_must_reference_accepted_message(base, clock):
    src = base.get(Source, "synthetic-cap")
    rej = ingest_cap(base, src, cap_text("exercise_reject", clock), clock).message
    base.add(_risk("synthetic-cap", now=clock.now(), source_class=SourceClass.OFFICIAL_WARNING, message_id=rej.id))
    with pytest.raises(ValueError):
        base.flush()


def test_forecast_source_cannot_hold_official_risk(base, clock):
    src = base.get(Source, "synthetic-cap")
    ok = ingest_cap(base, src, cap_text("rain_west", clock), clock).message
    base.add(_risk("synthetic-forecast", now=clock.now(), source_class=SourceClass.OFFICIAL_WARNING, message_id=ok.id))
    with pytest.raises(ValueError):
        base.flush()


def test_guidance_level_capped_at_three(base, clock):
    base.add(_risk("synthetic-forecast", now=clock.now(), level=4))
    with pytest.raises(IntegrityError):
        base.flush()


def test_guidance_can_never_produce_official_alert(base, clock):
    g = _risk("synthetic-forecast", now=clock.now(), alert_state="not_applicable")
    base.add(g)
    base.flush()
    base.add(Alert(alert_class=AlertClass.OFFICIAL, risk_id=g.id, subject="x", body="y", created_at=clock.now()))
    with pytest.raises(ValueError, match="cannot produce an alert labelled official"):
        base.flush()


def test_official_alert_needs_a_risk(base, clock):
    base.add(Alert(alert_class=AlertClass.OFFICIAL, risk_id=None, subject="x", body="y", created_at=clock.now()))
    with pytest.raises((ValueError, IntegrityError)):
        base.flush()


def test_guidance_notice_cannot_wrap_official_risk(base, clock):
    r = ingest_cap(base, base.get(Source, "synthetic-cap"), cap_text("rain_west", clock), clock).risk
    base.add(Alert(alert_class=AlertClass.GUIDANCE_NOTICE, risk_id=r.id, subject="x", body="y", created_at=clock.now()))
    with pytest.raises(ValueError):
        base.flush()


def test_engine_never_generates_from_guidance(seeded, clock):
    rep = generate_official_alerts(seeded, clock)
    assert rep.generated
    for a in rep.generated:
        r = seeded.get(Risk, a.risk_id)
        assert r.source_class is SourceClass.OFFICIAL_WARNING and a.alert_class is AlertClass.OFFICIAL
    assert not seeded.scalars(select(Alert).where(Alert.alert_class == AlertClass.OFFICIAL).join(Risk, Risk.id == Alert.risk_id)
                              .where(Risk.source_class != SourceClass.OFFICIAL_WARNING)).all()


def test_guidance_text_is_labelled_not_official(seeded):
    g = seeded.scalars(select(Risk).where(Risk.source_class == SourceClass.FORECAST_GUIDANCE)).first()
    subject, body = render_alert_text(g, AlertClass.GUIDANCE_NOTICE)
    assert "not an official warning" in subject.lower() and "NOT AN OFFICIAL WARNING" in body and "OFFICIAL WARNING L" not in subject


def test_ui_and_api_label_guidance_correctly(client, seeded):
    html = client.get("/map?county=nairobi&window=168").text
    assert 'data-voice="guide"' in html and "not an official warning" in html.lower()
    for chunk in html.split("<article")[1:]:
        head = chunk[:200]
        if 'data-voice="guide"' in chunk[:300]:
            assert "card official" not in head
    items = client.get("/api/v1/places/nairobi/risks?window=168").json()
    assert items and all(i["voice"] == "guide" and i["not_an_official_warning"] and i["source_class"] == "forecast_guidance" for i in items)
    kis = client.get("/api/v1/places/kisumu/risks").json()
    off = [i for i in kis if i["voice"] == "official"]
    assert off and all(i["source_class"] == "official_warning" and not i["not_an_official_warning"] for i in off)
    assert all(i["source_class"] == "forecast_guidance" for i in kis if i["voice"] != "official")


def test_community_observation_is_never_official():
    from climatepulse.models import Observation

    assert Observation.source_class is SourceClass.COMMUNITY_OBSERVATION
    assert voice_for(SourceClass.COMMUNITY_OBSERVATION, has_accepted_cap=True, source_is_official=True) is Voice.COMMUNITY
