"""Builds the sandbox notification providers for a request/CLI and dispatches deliveries."""

from __future__ import annotations

from sqlalchemy.orm import Session

from .alerts import attempt_delivery
from .clock import Clock
from .config import Settings
from .models import Alert
from .notify import SandboxMailer, SandboxSms


def providers(s: Session, clock: Clock) -> tuple[SandboxMailer, SandboxSms]:
    return SandboxMailer(s, clock), SandboxSms(s, clock)


def dispatch_alert_now(s: Session, alert: Alert, clock: Clock, settings: Settings) -> None:
    """Send an alert's QUEUED deliveries immediately through the sandbox providers (held ones stay held)."""
    mailer, sms = providers(s, clock)
    for d in list(alert.deliveries):
        if d.status.value == "queued":
            attempt_delivery(s, d, clock, mailer, sms, settings)
