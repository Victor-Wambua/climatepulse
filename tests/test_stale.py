
from climatepulse.alerts import generate_official_alerts
from climatepulse.ingest import ingest_cap
from climatepulse.models import Source
from climatepulse.stale import risk_is_active, risk_is_stale, source_health
from conftest import cap_text


def test_health_transitions_with_fake_clock(base, clock):
    s = base.get(Source, "synthetic-cap")
    s.max_age_minutes = 60
    assert source_health(s, clock.now()).state == "never"
    s.last_success_at = clock.now()
    assert source_health(s, clock.now()).state == "ok"
    clock.advance(minutes=59)
    assert source_health(s, clock.now()).state == "ok"
    clock.advance(minutes=2)
    h = source_health(s, clock.now())
    assert h.state == "stale" and h.is_stale
    s.last_attempt_at, s.last_error = clock.now(), "HTTP 503"
    assert source_health(s, clock.now()).state == "failing"
    s.enabled = False
    assert source_health(s, clock.now()).state == "disabled"


def test_max_age_is_configurable_per_source(base, clock):
    a, b = base.get(Source, "synthetic-cap"), base.get(Source, "synthetic-forecast")
    a.max_age_minutes, b.max_age_minutes = 10, 720
    a.last_success_at = b.last_success_at = clock.now()
    clock.advance(minutes=30)
    assert source_health(a, clock.now()).is_stale and not source_health(b, clock.now()).is_stale


def test_risk_staleness_and_expiry(base, clock):
    s = base.get(Source, "synthetic-cap")
    r = ingest_cap(base, s, cap_text("rain_west", clock, lasts_h=3), clock).risk
    assert not risk_is_stale(r, clock.now()) and risk_is_active(r, clock.now())
    clock.advance(hours=2)
    assert risk_is_stale(r, clock.now()) and risk_is_active(r, clock.now())  # stale but not expired: shown as last known
    clock.advance(hours=2)
    assert not risk_is_active(r, clock.now())  # expired


def test_alerts_not_generated_from_stale_source_then_resume(base, clock):
    s = base.get(Source, "synthetic-cap")
    r = ingest_cap(base, s, cap_text("flood_tana", clock, lasts_h=48), clock).risk
    clock.advance(hours=3)  # source goes stale (60 min) before the engine runs
    rep = generate_official_alerts(base, clock)
    assert rep.generated == [] and rep.skipped_stale == 1 and r.alert_state == "pending"
    s.last_success_at = clock.now()  # source recovers
    rep = generate_official_alerts(base, clock)
    assert len(rep.generated) == 1 and r.alert_state == "generated"


def test_expired_risk_never_alerts(base, clock):
    s = base.get(Source, "synthetic-cap")
    r = ingest_cap(base, s, cap_text("rain_west", clock, lasts_h=1), clock).risk
    clock.advance(hours=2)
    s.last_success_at = clock.now()
    rep = generate_official_alerts(base, clock)
    assert rep.generated == [] and rep.skipped_expired == 1 and r.alert_state == "skipped_expired"


def test_ui_shows_stale_banner(client, seeded, clock, app):
    assert 'id="stale-banner"' not in client.get("/map?county=kisumu").text
    clock.advance(hours=3)
    html = client.get("/map?county=kisumu").text
    assert 'id="stale-banner"' in html and "last known" in html and "stalebar" in html
    assert "Data may be out of date" in html
