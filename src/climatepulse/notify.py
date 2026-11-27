"""Notification providers. Email goes through a LOGGED SANDBOX mailer; SMS through an adapter interface with a sandbox implementation.

No real message ever leaves the machine. A real SMTP/SMS provider is an outstanding dependency (docs/DATA-SOURCES.md, docs/DEPLOYMENT.md).
Sandbox failure simulation: recipients at ``bounce.invalid`` bounce, ``fail.invalid`` fail transiently, ``flaky.invalid`` fails once then works.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

from sqlalchemy.orm import Session

from .clock import Clock
from .models import SandboxMessage


@dataclass
class ProviderResult:
    status: str  # sent | failed | bounced
    provider_ref: str = ""
    reason: str = ""


class Mailer(Protocol):
    def send(self, to: str, subject: str, body: str, *, key: str, attempt: int) -> ProviderResult: ...


class SmsProvider(Protocol):
    def send(self, to: str, text: str, *, key: str, attempt: int) -> ProviderResult: ...


def mask_email(e: str) -> str:
    local, _, dom = e.partition("@")
    return (local[:1] + "***@" + dom) if dom else "***"


def mask_phone(p: str) -> str:
    return p[:4] + "*****" + p[-2:] if len(p) > 6 else "***"


class SandboxMailer:
    """Logged sandbox mailer: records to ``sandbox_messages``; status 'sent' (never 'delivered': there is no real MTA)."""

    def __init__(self, s: Session, clock: Clock):
        self.s, self.clock = s, clock

    def send(self, to: str, subject: str, body: str, *, key: str, attempt: int) -> ProviderResult:
        dom = to.rpartition("@")[2].lower()
        if dom == "bounce.invalid":
            return ProviderResult("bounced", "", "Sandbox: mailbox does not exist (simulated hard bounce)")
        if dom == "fail.invalid" or (dom == "flaky.invalid" and attempt < 2):
            return ProviderResult("failed", "", "Sandbox: temporary provider failure (simulated)")
        ref = f"sbx-mail-{key[:12]}"
        self.s.add(SandboxMessage(channel="email", recipient_masked=mask_email(to), subject=subject, body=body, at=self.clock.now(), provider_ref=ref))
        return ProviderResult("sent", ref, "Accepted by SANDBOX mailer (no real email sent)")


class SandboxSms:
    """SMS sandbox: interface-only adapter. A verified SMS provider contract is an outstanding dependency."""

    def __init__(self, s: Session, clock: Clock):
        self.s, self.clock = s, clock

    def send(self, to: str, text: str, *, key: str, attempt: int) -> ProviderResult:
        ref = f"sbx-sms-{key[:12]}"
        self.s.add(SandboxMessage(channel="sms", recipient_masked=mask_phone(to), subject="", body=text, at=self.clock.now(), provider_ref=ref))
        return ProviderResult("sent", ref, "Accepted by SANDBOX SMS adapter (no real SMS sent)")
