from datetime import timedelta

import pytest
from sqlalchemy import func, select

from climatepulse import alerts as eng
from climatepulse.config import Settings
from climatepulse.domain import AlertClass, DeliveryStatus
from climatepulse.ingest import ingest_cap
from climatepulse.models import Alert, Delivery, DeliveryAttempt, SandboxMessage, Source
from climatepulse.notify import SandboxMailer, SandboxSms
from climatepulse.subs import SubInput, create_subscription
from conftest import cap_text

SET = Settings()


def sub(db, clock, place="kisumu", email="a@ok.invalid", hazards=("rain", "flood"), level=1, channels=("email",), phone="", **kw):
    s, _t, errs = create_subscription(db, clock, SubInput(place_id=place, hazards=list(hazards), min_level=level, channels=list(channels), email=email,
                                                          phone=phone, consent=True, **kw), "k")
    assert not errs, errs
    return s


def run(db, clock):
    return eng.evaluate(db, clock, SandboxMailer(db, clock), SandboxSms(db, clock), SET)


@pytest.fixture
def cap(base, clock):
    s = base.get(Source, "synthetic-cap")
    return lambda name, **kw: ingest_cap(base, s, cap_text(name, clock, **kw), clock)


def test_matching_by_place_hazard_level(base, clock, cap):
    k = sub(base, clock, "kisumu")
    sub(base, clock, "nairobi", email="n@ok.invalid")  # wrong place
    sub(base, clock, "kisumu", email="h@ok.invalid", hazards=("heat",))  # wrong hazard
    sub(base, clock, "kisumu", email="l@ok.invalid", level=3)  # level too low (L2 rain)
    r = cap("rain_west").risk
    assert eng.matching_subscriptions(base, r) == [k]


def test_subcounty_subscription_matches_county_warning(base, clock, cap):
    s = sub(base, clock, "kisumu:nyando")
    assert eng.matching_subscriptions(base, cap("rain_west").risk) == [s]


def test_generation_and_delivery_end_to_end(base, clock, cap):
    sub(base, clock)
    cap("rain_west")
    out = run(base, clock)
    assert out["official_generated"] == 1 and out["dispatched"] == 1
    a = base.scalar(select(Alert).where(Alert.alert_class == AlertClass.OFFICIAL))
    assert a.level == 2 and "OFFICIAL WARNING" in a.subject and "SYNTHETIC" in a.subject
    d = a.deliveries[0]
    assert d.status is DeliveryStatus.SENT and d.attempts == 1 and "SANDBOX" in d.reason
    assert base.scalar(select(func.count()).select_from(SandboxMessage)) == 1


def test_idempotent_no_duplicate_sends(base, clock, cap):
    sub(base, clock)
    cap("rain_west")
    run(base, clock)
    run(base, clock)
    run(base, clock)
    assert base.scalar(select(func.count()).select_from(Alert)) == 1
    assert base.scalar(select(func.count()).select_from(Delivery)) == 1
    assert base.scalar(select(func.count()).select_from(SandboxMessage)) == 1


def test_duplicate_delivery_rows_blocked_by_key(base, clock, cap):
    s = sub(base, clock)
    cap("rain_west")
    run(base, clock)
    a = base.scalar(select(Alert))
    assert eng._create_delivery(base, a, s, "email", clock.now()) is None
    assert base.scalar(select(func.count()).select_from(Delivery)) == 1


def test_update_creates_new_alert_for_same_subscriber(base, clock, cap):
    sub(base, clock, "garissa", hazards=("flood",))
    cap("flood_tana")
    run(base, clock)
    cap("flood_tana_update")
    run(base, clock)
    alerts = base.scalars(select(Alert).order_by(Alert.id)).all()
    assert [a.level for a in alerts] == [3, 4]
    assert base.scalar(select(func.count()).select_from(SandboxMessage)) == 2


def test_quiet_hours_hold_sms_and_level3_bypasses(base, clock, cap):
    # clock is 06:00 UTC = 09:00 EAT; quiet 08-10 EAT
    sub(base, clock, "kisumu", channels=("sms",), phone="+254712345678", quiet_start=8, quiet_end=10)
    cap("rain_west")  # L2 -> held
    run(base, clock)
    d = base.scalar(select(Delivery))
    assert d.status is DeliveryStatus.HELD and d.next_attempt_at is not None
    run(base, clock)
    assert base.get(Delivery, d.id).status is DeliveryStatus.HELD  # still in quiet hours
    clock.advance(hours=1, minutes=1)
    base.get(Source, "synthetic-cap").last_success_at = clock.now()
    run(base, clock)
    assert base.get(Delivery, d.id).status is DeliveryStatus.SENT


def test_level3_official_bypasses_quiet_hours(base, clock, cap):
    sub(base, clock, "garissa", hazards=("flood",), channels=("sms",), phone="+254712345678", quiet_start=8, quiet_end=10)
    cap("flood_tana")
    run(base, clock)
    assert base.scalar(select(Delivery)).status is DeliveryStatus.SENT


def test_quiet_hours_wrap_midnight(base, clock):
    s = sub(base, clock, channels=("sms",), phone="+254712345678", quiet_start=22, quiet_end=6)
    from datetime import UTC, datetime

    assert eng.in_quiet_hours(s, datetime(2026, 11, 27, 20, 0, tzinfo=UTC))  # 23:00 EAT
    assert not eng.in_quiet_hours(s, datetime(2026, 11, 27, 12, 0, tzinfo=UTC))


def test_failed_delivery_retries_with_backoff_then_exhausts(base, clock, cap):
    sub(base, clock, email="x@fail.invalid")
    cap("rain_west")
    run(base, clock)
    d = base.scalar(select(Delivery))
    assert d.status is DeliveryStatus.FAILED and d.attempts == 1 and d.next_attempt_at == clock.now() + timedelta(minutes=5)
    run(base, clock)
    assert d.attempts == 1  # not yet due
    clock.advance(minutes=6)
    base.get(Source, "synthetic-cap").last_success_at = clock.now()
    run(base, clock)
    assert d.attempts == 2 and d.next_attempt_at == clock.now() + timedelta(minutes=30)
    clock.advance(minutes=31)
    run(base, clock)
    assert d.attempts == 3 and d.status is DeliveryStatus.FAILED and d.next_attempt_at is None and "exhausted" in d.reason
    clock.advance(days=1)
    run(base, clock)
    assert d.attempts == 3
    assert [a.outcome for a in base.scalars(select(DeliveryAttempt).where(DeliveryAttempt.delivery_id == d.id))] == ["failed"] * 3


def test_flaky_recovers_and_bounce_is_terminal_but_manually_retryable(base, clock, cap):
    sub(base, clock, email="f@flaky.invalid")
    sub(base, clock, email="b@bounce.invalid")
    cap("rain_west")
    run(base, clock)
    ds = {d.subscription.email: d for d in base.scalars(select(Delivery))}
    assert ds["b@bounce.invalid"].status is DeliveryStatus.BOUNCED and ds["b@bounce.invalid"].next_attempt_at is None
    clock.advance(minutes=6)
    base.get(Source, "synthetic-cap").last_success_at = clock.now()
    run(base, clock)
    assert ds["f@flaky.invalid"].status is DeliveryStatus.SENT and ds["f@flaky.invalid"].attempts == 2
    assert ds["b@bounce.invalid"].attempts == 1
    assert eng.manual_retry(base, ds["b@bounce.invalid"], clock, SandboxMailer(base, clock), SandboxSms(base, clock), SET)
    assert ds["b@bounce.invalid"].attempts == 2
    assert not eng.manual_retry(base, ds["f@flaky.invalid"], clock, SandboxMailer(base, clock), SandboxSms(base, clock), SET)  # sent: never resent


def test_inactive_subscription_suppressed(base, clock, cap):
    s = sub(base, clock)
    cap("rain_west")
    eng.generate_official_alerts(base, clock)
    s.active = False
    eng.dispatch_due_deliveries(base, clock, SandboxMailer(base, clock), SandboxSms(base, clock), SET)
    assert base.scalar(select(Delivery)).status is DeliveryStatus.SUPPRESSED


def test_guidance_digest_is_optin_and_labelled(seeded, clock):
    from climatepulse.models import Subscription

    in_s = sub(seeded, clock, "nairobi", hazards=("rain",), digest_optin=True, email="d@ok.invalid")
    sub(seeded, clock, "nairobi", hazards=("rain",), email="n@ok.invalid")
    out = eng.generate_guidance_digest(seeded, clock)
    assert out and all(a.alert_class is AlertClass.GUIDANCE_NOTICE for a in out)
    assert all(d.subscription_id == in_s.id for a in out for d in a.deliveries)
    assert all("not an official warning" in a.subject.lower() for a in out)
    assert eng.generate_guidance_digest(seeded, clock) == []  # idempotent
    _ = Subscription


def test_no_alert_when_nobody_matches_still_marks_generated(base, clock, cap):
    r = cap("rain_west").risk
    out = run(base, clock)
    assert out["official_generated"] == 1 and r.alert_state == "generated"


def test_validation_errors(base, clock):
    from climatepulse.subs import validate

    e = validate(base, SubInput(place_id="nowhere", hazards=[], min_level=9, channels=["sms"], phone="0712", consent=False))
    assert {"place", "hazards", "min_level", "phone", "consent"} <= set(e)
    e = validate(base, SubInput(place_id="kisumu", hazards=["rain"], channels=["email"], email="not-an-email", consent=True))
    assert set(e) == {"email"}
