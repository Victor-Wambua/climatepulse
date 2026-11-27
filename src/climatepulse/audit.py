"""Tamper-evident audit log: each row stores sha256(prev_hash | fields)."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from .clock import Clock
from .crypto import sha256_hex
from .models import AuditLog


def audit(s: Session, clock: Clock, actor: str, action: str, target: str = "", detail: str = "", ip: str = "") -> AuditLog:
    prev = s.scalars(select(AuditLog).order_by(AuditLog.id.desc())).first()
    prev_hash = prev.hash if prev else ""
    now = clock.now()
    row = AuditLog(at=now, actor=actor[:120], action=action[:60], target=target[:160], detail=detail[:400], ip=ip[:64], prev_hash=prev_hash)
    row.hash = sha256_hex("|".join([prev_hash, now.isoformat(), row.actor, row.action, row.target, row.detail, row.ip]))
    s.add(row)
    s.flush()
    return row


def verify_chain(s: Session) -> bool:
    prev = ""
    for r in s.scalars(select(AuditLog).order_by(AuditLog.id)):
        expect = sha256_hex("|".join([prev, r.at.isoformat(), r.actor, r.action, r.target, r.detail, r.ip]))
        if r.prev_hash != prev or r.hash != expect:
            return False
        prev = r.hash
    return True
