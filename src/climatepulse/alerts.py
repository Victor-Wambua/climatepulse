"""Alert engine.

Rules (docs/ARCHITECTURE.md):
* Official alerts are generated ONLY from official_warning risks created by an Accepted CAP ingest, whose source is enabled and
  non-stale at generation time, and which are still valid (not expired, cancelled or superseded).
* Non-official classes can only ever produce a clearly-labelled GUIDANCE NOTICE digest, for subscribers who opted in.
* Deliveries are idempotent: one row per (subscription, alert, channel) enforced by a unique idempotency key.
* Quiet hours apply to SMS; Level 3-4 official alerts bypass them. Failed deliveries retry with back-off, then stop.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from .clock import EAT, Clock, fmt_eat
from .config import Settings
from .crypto import sha256_hex
from .domain import ALERT_CLASS_LABEL, LEVEL_NAME, AlertClass, DeliveryStatus, SourceClass
from .models import Alert, Delivery, DeliveryAttempt, Risk, Subscription
from .notify import Mailer, SmsProvider
from .stale import risk_is_active, source_health

DISCLAIMER = (
    "ClimatePulse repackages official information and labelled model guidance. It is not an issuing authority. "
    "Follow instructions from the Kenya Meteorological Department, NDOC and your county. Email/SMS can fail or be delayed."
)


@dataclass
class GenerationReport:
    generated: list[Alert]
    skipped_stale: int = 0
    skipped_expired: int = 0


def in_quiet_hours(sub: Subscription, now: datetime) -> bool:
    if sub.quiet_start is None or sub.quiet_end is None or sub.quiet_start == sub.quiet_end:
        return False
    h = now.astimezone(EAT).hour
    if sub.quiet_start < sub.quiet_end:
        return sub.quiet_start <= h < sub.quiet_end
    return h >= sub.quiet_start or h < sub.quiet_end


def quiet_end_time(sub: Subscription, now: datetime) -> datetime:
    local = now.astimezone(EAT)
    end = local.replace(hour=sub.quiet_end or 0, minute=0, second=0, microsecond=0)
    if end <= local:
        end += timedelta(days=1)
    return end


def matching_subscriptions(s: Session, risk: Risk) -> list[Subscription]:
    """Active, consented subscriptions for a county the risk covers (or the parent county of a subcounty subscription)."""
    out = []
    for sub in s.scalars(select(Subscription).where(Subscription.active.is_(True))):
        county = sub.place.parent_id or sub.place_id
        if county not in (risk.place_ids or []):
            continue
        if risk.hazard.value not in (sub.hazards or []) or risk.level < sub.min_level:
            continue
        out.append(sub)
    return out


def render_alert_text(risk: Risk, alert_class: AlertClass, base_url: str = "") -> tuple[str, str]:
    from .domain import HAZARD_LABEL

    label = ALERT_CLASS_LABEL[alert_class]
    syn = " [SYNTHETIC EXAMPLE, NOT A REAL WARNING]" if risk.is_synthetic else ""
    if alert_class is AlertClass.OFFICIAL:
        subject = f"OFFICIAL WARNING L{risk.level} {LEVEL_NAME[risk.level]}: {risk.title}{syn}"
        head = f"{label}{syn}\nIssued by: {risk.issuer}"
    else:
        subject = f"FORECAST GUIDANCE (not an official warning): {risk.title}{syn}"
        head = f"FORECAST GUIDANCE: NOT AN OFFICIAL WARNING{syn}\nSource: {risk.issuer}"
    body = "\n".join([
        head, f"Hazard: {HAZARD_LABEL[risk.hazard]}  |  Level: {'Indicative ' if alert_class is not AlertClass.OFFICIAL else ''}{risk.level} ({LEVEL_NAME[risk.level]})",
        f"Published: {fmt_eat(risk.published_at)}", f"Valid: {fmt_eat(risk.valid_from)} to {fmt_eat(risk.valid_to)}",
        f"Coverage: {risk.coverage_text}", f"How sure: {risk.certainty}. {risk.uncertainty}", "",
        "What to do:", *[f"- {a}" for a in risk.actions.get("all", [])], "",
        ("The issuer's original message governs." if alert_class is AlertClass.OFFICIAL else "This is model output. If an official warning exists it is sent separately."),
        DISCLAIMER,
    ])
    return subject, body


def _idem(sub_id: int | None, alert_id: int, channel: str) -> str:
    return sha256_hex(f"{sub_id}|{alert_id}|{channel}")


def _create_delivery(s: Session, alert: Alert, sub: Subscription, channel: str, now: datetime) -> Delivery | None:
    d = Delivery(alert_id=alert.id, subscription_id=sub.id, channel=channel, status=DeliveryStatus.QUEUED,
                 idempotency_key=_idem(sub.id, alert.id, channel), created_at=now, updated_at=now)
    try:
        with s.begin_nested():
            s.add(d)
            s.flush()
    except IntegrityError:
        return None  # duplicate: already created (idempotent)
    if channel == "sms" and in_quiet_hours(sub, now) and not (alert.alert_class is AlertClass.OFFICIAL and alert.level >= 3):
        d.status = DeliveryStatus.HELD
        d.next_attempt_at = quiet_end_time(sub, now)
        d.reason = "Held for quiet hours; will send when they end"
        s.add(DeliveryAttempt(delivery_id=d.id, at=now, outcome="held", detail=d.reason))
    return d


def generate_official_alerts(s: Session, clock: Clock) -> GenerationReport:
    """Generate alerts from valid, non-stale, accepted official risks. Idempotent: each risk is generated once."""
    now = clock.now()
    rep = GenerationReport([])
    risks = list(s.scalars(select(Risk).where(Risk.source_class == SourceClass.OFFICIAL_WARNING, Risk.alert_state == "pending")
                           .order_by(Risk.id)))
    for risk in risks:
        # defence in depth: the voice rule, not just the column, must agree
        if not risk.is_official or risk.message is None or risk.message.result != "accepted":
            continue
        if risk.cancelled or risk.superseded_by_id is not None:
            risk.alert_state = "superseded"
            continue
        if risk.valid_to <= now:
            risk.alert_state = "skipped_expired"
            risk.alerts_generated_at = now
            rep.skipped_expired += 1
            continue
        if source_health(risk.source, now).is_stale:
            rep.skipped_stale += 1  # stays pending: re-evaluated once the source is healthy again
            continue
        if not risk_is_active(risk, now, until=risk.valid_to):
            continue
        subject, body = render_alert_text(risk, AlertClass.OFFICIAL)
        alert = Alert(alert_class=AlertClass.OFFICIAL, risk_id=risk.id, subject=subject, body=body,
                      place_id=(risk.place_ids or [""])[0] or None, hazard=risk.hazard.value, level=risk.level, created_at=now)
        s.add(alert)
        s.flush()
        for sub in matching_subscriptions(s, risk):
            for ch in sub.channels:
                _create_delivery(s, alert, sub, ch, now)
        risk.alert_state = "generated"
        risk.alerts_generated_at = now
        rep.generated.append(alert)
    s.flush()
    return rep


def generate_guidance_digest(s: Session, clock: Clock) -> list[Alert]:
    """Opt-in digest of forecast guidance. Always class guidance_notice, never official; skips stale/expired sources."""
    now = clock.now()
    out: list[Alert] = []
    risks = list(s.scalars(select(Risk).where(Risk.source_class == SourceClass.FORECAST_GUIDANCE, Risk.alert_state == "not_applicable",
                                              Risk.valid_to > now)))
    for risk in risks:
        if source_health(risk.source, now).is_stale or risk.superseded_by_id is not None:
            continue
        existing = s.scalar(select(Alert.id).where(Alert.risk_id == risk.id, Alert.alert_class == AlertClass.GUIDANCE_NOTICE))
        if existing:
            continue
        subs = [x for x in s.scalars(select(Subscription).where(Subscription.active.is_(True), Subscription.digest_optin.is_(True)))
                if (x.place.parent_id or x.place_id) in (risk.place_ids or []) and risk.hazard.value in (x.hazards or []) and risk.level >= x.min_level]
        if not subs:
            continue
        subject, body = render_alert_text(risk, AlertClass.GUIDANCE_NOTICE)
        alert = Alert(alert_class=AlertClass.GUIDANCE_NOTICE, risk_id=risk.id, subject=subject, body=body,
                      place_id=(risk.place_ids or [""])[0] or None, hazard=risk.hazard.value, level=risk.level, created_at=now)
        s.add(alert)
        s.flush()
        for sub in subs:
            for ch in sub.channels:
                _create_delivery(s, alert, sub, ch, now)
        out.append(alert)
    s.flush()
    return out


def queue_test_message(s: Session, sub: Subscription, clock: Clock) -> Alert:
    now = clock.now()
    subject = "ClimatePulse test message (sandbox)"
    body = ("This is a TEST message confirming your ClimatePulse alert subscription. It is not a warning.\n"
            f"Place: {sub.place.name}. Hazards: {', '.join(sub.hazards)}. Minimum level: {sub.min_level}.\n" + DISCLAIMER)
    alert = Alert(alert_class=AlertClass.SYSTEM_TEST, risk_id=None, subject=subject, body=body, place_id=sub.place_id, created_at=now)
    s.add(alert)
    s.flush()
    for ch in sub.channels:
        _create_delivery(s, alert, sub, ch, now)
    return alert


def _unsubscribe_footer(sub: Subscription) -> str:
    return "\nManage or stop these alerts with the link in your subscription confirmation. Reply STOP is not supported in the sandbox."


def attempt_delivery(s: Session, d: Delivery, clock: Clock, mailer: Mailer, sms: SmsProvider, settings: Settings) -> None:
    now = clock.now()
    sub = d.subscription
    d.attempts += 1
    if sub is None or not sub.active:
        d.status, d.reason = DeliveryStatus.SUPPRESSED, "Subscription inactive or removed"
        s.add(DeliveryAttempt(delivery_id=d.id, at=now, outcome="suppressed", detail=d.reason))
        d.updated_at = now
        return
    if d.channel == "email":
        res = mailer.send(sub.email or "", d.alert.subject, d.alert.body + _unsubscribe_footer(sub), key=d.idempotency_key, attempt=d.attempts)
    else:
        text = f"{d.alert.subject}. See ClimatePulse for details. Not delivered by an authority."[:300]
        res = sms.send(sub.phone or "", text, key=d.idempotency_key, attempt=d.attempts)
    d.updated_at = now
    d.reason = res.reason
    d.provider_ref = res.provider_ref
    s.add(DeliveryAttempt(delivery_id=d.id, at=now, outcome=res.status, detail=res.reason))
    if res.status == "sent":
        d.status, d.next_attempt_at = DeliveryStatus.SENT, None
    elif res.status == "bounced":
        d.status, d.next_attempt_at = DeliveryStatus.BOUNCED, None
    else:
        d.status = DeliveryStatus.FAILED
        if d.attempts < settings.delivery_max_attempts:
            backoff = settings.delivery_backoff_minutes[min(d.attempts - 1, len(settings.delivery_backoff_minutes) - 1)]
            d.next_attempt_at = now + timedelta(minutes=backoff)
        else:
            d.next_attempt_at = None
            d.reason += " (retries exhausted)"


def dispatch_due_deliveries(s: Session, clock: Clock, mailer: Mailer, sms: SmsProvider, settings: Settings) -> int:
    """Send queued deliveries; release held ones whose time has come; retry failed ones whose back-off has elapsed."""
    now = clock.now()
    n = 0
    due = s.scalars(select(Delivery).where(
        (Delivery.status == DeliveryStatus.QUEUED)
        | (Delivery.status.in_([DeliveryStatus.HELD, DeliveryStatus.FAILED]) & (Delivery.next_attempt_at <= now))
    ).order_by(Delivery.id))
    for d in list(due):
        attempt_delivery(s, d, clock, mailer, sms, settings)
        n += 1
    s.flush()
    return n


def manual_retry(s: Session, d: Delivery, clock: Clock, mailer: Mailer, sms: SmsProvider, settings: Settings) -> bool:
    """Operator retry of a failed/bounced delivery. Re-uses the same row (and key), so it can never double-send a 'sent' one."""
    if d.status not in (DeliveryStatus.FAILED, DeliveryStatus.BOUNCED):
        return False
    attempt_delivery(s, d, clock, mailer, sms, settings)
    return True


def evaluate(s: Session, clock: Clock, mailer: Mailer, sms: SmsProvider, settings: Settings) -> dict[str, int]:
    """The scheduled job (``climatepulse evaluate-alerts``): generate from valid inputs, digest, then dispatch."""
    rep = generate_official_alerts(s, clock)
    dig = generate_guidance_digest(s, clock)
    sent = dispatch_due_deliveries(s, clock, mailer, sms, settings)
    return {"official_generated": len(rep.generated), "guidance_generated": len(dig), "skipped_stale": rep.skipped_stale,
            "skipped_expired": rep.skipped_expired, "dispatched": sent}
