"""CAP ingestion pipeline: validate -> accept/reject -> create official Risk rows. Rejections are kept for the operator log.

Official warnings come ONLY through this function. Eight checks run; any failure rejects the message and no Risk is created.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import timedelta
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from .clock import Clock, fmt_eat
from .crypto import sha256_hex
from .domain import SEVERITY_LEVEL, SourceClass, classify_hazard
from .geo import match_places
from .models import IngestedMessage, Risk, Source
from .sources.cap import CapAlert, CapError, CapInfo, effective_window, parse_cap


@dataclass
class IngestResult:
    message: IngestedMessage
    risk: Risk | None
    accepted: bool
    reasons: list[str]


def _check(name: str, ok: bool, detail: str = "") -> dict[str, Any]:
    return {"name": name, "ok": ok, "detail": detail}


def _geometry(info: CapInfo) -> dict[str, Any]:
    g: dict[str, Any] = {"polygons": [], "circles": [], "geocodes": [], "area_desc": []}
    for a in info.areas:
        g["area_desc"].append(a.desc)
        g["polygons"].extend([[list(p) for p in ring] for ring in a.polygons])
        g["circles"].extend([{"lat": c[0], "lon": c[1], "radius_km": c[2]} for c in a.circles])
        g["geocodes"].extend([{"name": n, "value": v} for n, v in a.geocodes])
    return g


def _actions(info: CapInfo) -> dict[str, list[str]]:
    lines = [ln.strip() for ln in info.instruction.replace("\r", "").split("\n") if ln.strip()]
    if len(lines) == 1:
        lines = [s.strip() + "." for s in lines[0].split(". ") if s.strip()] if ". " in lines[0] else lines
    return {"all": [ln.rstrip(".") + "." if not ln.endswith((".", "!", "?")) else ln for ln in lines]}


def ingest_cap(
    s: Session,
    source: Source,
    xml: str | bytes,
    clock: Clock,
    *,
    max_bytes: int = 262144,
) -> IngestResult:
    now = clock.now()
    raw = xml if isinstance(xml, str) else xml.decode("utf-8", errors="replace")
    checksum = sha256_hex(raw)
    checks: list[dict[str, Any]] = []
    reasons: list[str] = []
    cap: CapAlert | None = None
    info: CapInfo | None = None

    def reject(code: str) -> None:
        reasons.append(code)

    # 1 size + well-formed + CAP 1.2 required fields
    if len(raw.encode()) > max_bytes:
        checks.append(_check("well_formed_cap_1_2", False, "message too large"))
        reject("too_large")
    else:
        try:
            cap = parse_cap(raw)
            info = cap.primary_info()
            checks.append(_check("well_formed_cap_1_2", True, "CAP 1.2 structure valid"))
        except CapError as exc:
            checks.append(_check("well_formed_cap_1_2", False, str(exc)))
            reject(exc.code)

    msg = IngestedMessage(
        source_id=source.id,
        cap_identifier=cap.identifier if cap else "",
        sender=cap.sender if cap else "",
        sent_at=cap.sent if cap else None,
        msg_type=cap.msg_type if cap else "",
        retrieved_at=now,
        raw_xml=raw[:max_bytes],
        checksum=checksum,
        result="rejected",
    )

    if cap is not None:
        # 2 source must be an enabled official CAP source
        ok = source.enabled and source.adapter == "cap" and source.source_class is SourceClass.OFFICIAL_WARNING
        checks.append(_check("source_is_official_cap", ok, source.name))
        if not ok:
            reject("source_not_official_cap")
        # 3 sender allow-list
        allowed = [a.lower() for a in (source.allowed_senders or [])]
        ok = cap.sender.lower() in allowed
        checks.append(_check("sender_allow_listed", ok, cap.sender if ok else f"{cap.sender!r} is not allow-listed for this source"))
        if not ok:
            reject("sender_not_allowed")
        # 4 status Actual + public scope + supported msgType
        ok = cap.status == "Actual" and cap.scope == "Public" and cap.msg_type in ("Alert", "Update", "Cancel")
        checks.append(_check("actual_public_message", ok, f"status={cap.status} scope={cap.scope} msgType={cap.msg_type}"))
        if cap.status != "Actual":
            reject("status_not_actual")
        if cap.scope != "Public":
            reject("scope_not_public")
        if cap.msg_type not in ("Alert", "Update", "Cancel"):
            reject("msgtype_unsupported")
        # 5 freshness: not expired, not future-dated
        expires = info.expires if info else None
        fresh = (expires is None or expires > now) and cap.sent <= now + timedelta(minutes=10)
        if cap.msg_type == "Cancel":
            fresh = cap.sent <= now + timedelta(minutes=10)
        checks.append(_check("not_expired_not_future", fresh, f"expires {fmt_eat(expires)}" if expires else "no expiry given"))
        if not fresh:
            reject("expired" if (expires and expires <= now) else "future_dated")
        # 6 duplicates
        dup = s.scalar(
            select(IngestedMessage.id).where(
                IngestedMessage.source_id == source.id, IngestedMessage.result == "accepted",
                (IngestedMessage.checksum == checksum)
                | ((IngestedMessage.sender == cap.sender) & (IngestedMessage.cap_identifier == cap.identifier)
                   & (IngestedMessage.sent_at == cap.sent)),
            )
        )
        checks.append(_check("not_duplicate", dup is None, "already ingested" if dup else "new message"))
        if dup:
            reject("duplicate")
        if cap.msg_type != "Cancel":
            # 7 severity + hazard classification
            sev_ok = bool(info and info.severity in SEVERITY_LEVEL)
            haz = classify_hazard(info.event if info else "", *(v for _, v in (info.event_codes if info else [])), info.headline if info else "")
            checks.append(_check("severity_and_hazard_recognised", sev_ok and haz is not None,
                                 f"severity={info.severity if info else '?'}; hazard={haz.value if haz else 'unrecognised'}"))
            if not sev_ok:
                reject("severity_unknown")
            if haz is None:
                reject("hazard_unrecognised")
            # 8 area resolves to at least one place
            geometry = _geometry(info) if info else {}
            places, notes = match_places(s, geometry) if info else ([], [])
            checks.append(_check("area_resolved", bool(places), ", ".join(places) if places else "no known county matched the area"))
            if not places:
                reject("area_unresolved")
        else:
            haz, geometry, places, notes = None, {}, [], []

    msg.checks = checks
    msg.reasons = reasons
    accepted = bool(cap) and not reasons
    msg.result = "accepted" if accepted else "rejected"
    s.add(msg)
    s.flush()
    risk: Risk | None = None
    if accepted and cap is not None and info is not None:
        if cap.msg_type == "Cancel":
            _apply_cancel(s, source, cap)
        else:
            if haz is None:
                raise RuntimeError("haz missing")
            risk = _build_risk(s, source, msg, cap, info, haz, geometry, places, notes)
            _supersede(s, source, cap, risk)
        source.last_success_at = now
    s.flush()
    return IngestResult(msg, risk, accepted, reasons)


def _build_risk(s, source, msg, cap, info, haz, geometry, places, notes) -> Risk:
    start, end = effective_window(cap, info)
    published = info.effective or cap.sent
    area_names = "; ".join(geometry.get("area_desc", []))
    risk = Risk(
        ref=f"{source.id}:{sha256_hex(f'{cap.sender}|{cap.identifier}|{cap.sent.isoformat()}')[:32]}",
        source_class=SourceClass.OFFICIAL_WARNING,
        source_id=source.id,
        message_id=msg.id,
        hazard=haz,
        level=SEVERITY_LEVEL[info.severity],
        title=info.headline or info.event,
        published_at=published,
        valid_from=start,
        valid_to=end or (start + timedelta(hours=24)),
        certainty=info.certainty,
        urgency=info.urgency,
        severity=info.severity,
        uncertainty=f'Issuer rates this "{info.certainty}" and urgency "{info.urgency}". '
        + ("No expiry was given: ClimatePulse shows 24 h from onset." if end is None else ""),
        why=info.description,
        issuer=info.sender_name or cap.sender,
        coverage_text=f"{area_names}. " + " ".join(notes),
        geometry=geometry,
        place_ids=places,
        actions=_actions(info),
        web_url=info.web,
        data_class="synthetic test data" if source.is_synthetic else "officially published",
        is_synthetic=source.is_synthetic,
    )
    s.add(risk)
    s.flush()
    return risk


def _find_referenced(s: Session, source: Source, cap: CapAlert) -> list[Risk]:
    out = []
    for sender, ident, sent in cap.references:
        for r in s.scalars(select(Risk).join(IngestedMessage, IngestedMessage.id == Risk.message_id).where(
            Risk.source_id == source.id, IngestedMessage.sender == sender, IngestedMessage.cap_identifier == ident)):
            if r.published_at is not None and sent:
                out.append(r)
    return out


def _supersede(s: Session, source: Source, cap: CapAlert, new: Risk) -> None:
    if cap.msg_type != "Update":
        return
    for old in _find_referenced(s, source, cap):
        if old.id != new.id:
            old.superseded_by_id = new.id
            if old.alert_state == "pending":
                old.alert_state = "superseded"


def _apply_cancel(s: Session, source: Source, cap: CapAlert) -> None:
    for old in _find_referenced(s, source, cap):
        old.cancelled = True
        if old.alert_state == "pending":
            old.alert_state = "superseded"
