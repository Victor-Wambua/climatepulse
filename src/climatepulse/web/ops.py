"""Operator console: source health, ingest pipeline, moderation, deliveries/retry, audit, source config, API keys, users, content review.

RBAC: operators (county/NGO org users) and platform admins, both TOTP-protected. Moderation by operators is limited to their org's counties.
"""

from __future__ import annotations

from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import RedirectResponse
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from .. import alerts as engine
from ..audit import audit, verify_chain
from ..crypto import hash_token, token_urlsafe
from ..delivery_runner import providers
from ..domain import DeliveryStatus, Role, SourceClass, TermsStatus
from ..ingest import ingest_cap
from ..models import ApiKey, Delivery, EmergencyContact, GuidanceItem, IngestedMessage, Observation, Organization, Source, User
from ..seed import CAP_FIXTURES, cap_fixture_text
from ..stale import source_health
from .deps import client_ip, get_db, read_form, require_admin, require_staff, state
from .render import render

router = APIRouter(prefix="/ops")
FIXTURES = CAP_FIXTURES + ["flood_tana_update", "exercise_reject"]
SCOPES = ["alerts:read", "notifications:write"]


def _can_moderate(user: User, ob: Observation) -> bool:
    if user.role is Role.ADMIN:
        return True
    county = ob.place.parent_id or ob.place_id
    return bool(user.org and county in (user.org.place_ids or []))


def _tabs(user: User) -> list[tuple[str, str]]:
    t = [("/ops", "Source health"), ("/ops/ingest", "Ingest CAP"), ("/ops/pipeline", "Alert pipeline"), ("/ops/deliveries", "Deliveries"),
         ("/ops/moderation", "Moderation"), ("/ops/audit", "Audit log"), ("/ops/keys", "API keys")]
    if user.role is Role.ADMIN:
        t += [("/ops/sources", "Sources"), ("/ops/content", "Guidance review"), ("/ops/users", "Users")]
    return t


def _r(request: Request, db: Session, user: User, name: str, ctx: dict, active: str, status: int = 200):  # type: ignore[no-untyped-def,type-arg]
    return render(request, name, {**ctx, "tabs": _tabs(user), "optab": active}, db=db, user=user, active="ops", status=status)


@router.get("", include_in_schema=False)
def dashboard(request: Request, db: Session = Depends(get_db), user: User = Depends(require_staff)):  # type: ignore[no-untyped-def]
    now = state(request).clock.now()
    day = now - timedelta(hours=24)
    kp = {
        "alerts24": db.scalar(select(func.count()).select_from(engine.Alert).where(engine.Alert.created_at >= day)) or 0,
        "sent": db.scalar(select(func.count()).select_from(Delivery).where(Delivery.status == DeliveryStatus.SENT)) or 0,
        "failed": db.scalar(select(func.count()).select_from(Delivery).where(Delivery.status.in_([DeliveryStatus.FAILED, DeliveryStatus.BOUNCED]))) or 0,
        "held": db.scalar(select(func.count()).select_from(Delivery).where(Delivery.status == DeliveryStatus.HELD)) or 0,
        "pending_obs": db.scalar(select(func.count()).select_from(Observation).where(Observation.status == "unverified")) or 0,
        "rejected_msgs": db.scalar(select(func.count()).select_from(IngestedMessage).where(IngestedMessage.result == "rejected")) or 0,
    }
    srcs = [(s, source_health(s, now)) for s in db.scalars(select(Source).order_by(Source.id))]
    msgs = list(db.scalars(select(IngestedMessage).order_by(IngestedMessage.id.desc()).limit(8)))
    return _r(request, db, user, "ops_dashboard.html", dict(kp=kp, srcs=srcs, msgs=msgs), "/ops")


@router.get("/ingest", include_in_schema=False)
def ingest_form(request: Request, db: Session = Depends(get_db), user: User = Depends(require_staff)):  # type: ignore[no-untyped-def]
    cap_sources = list(db.scalars(select(Source).where(Source.adapter == "cap")))
    return _r(request, db, user, "ops_ingest.html", dict(cap_sources=cap_sources, fixtures=FIXTURES, result=None, engine_result=None), "/ops/ingest")


@router.post("/ingest", include_in_schema=False)
async def ingest_submit(request: Request, db: Session = Depends(get_db), user: User = Depends(require_staff)):  # type: ignore[no-untyped-def]
    st = state(request)
    form = await read_form(request)
    src = db.get(Source, str(form.get("source", "")))
    if src is None or src.adapter != "cap":
        raise HTTPException(422, "Choose a CAP source.")
    fixture = str(form.get("fixture", ""))
    xml = str(form.get("xml", "")).strip()
    upload = form.get("xml_file")
    if upload is not None and getattr(upload, "filename", ""):
        xml = (await upload.read(st.settings.max_cap_bytes + 1)).decode("utf-8", errors="replace")
    if fixture:
        if fixture not in FIXTURES or not src.is_synthetic:
            raise HTTPException(422, "Fixtures can only be loaded into the synthetic source.")
        ref = None
        xml = cap_fixture_text(fixture, st.clock.now(), sent_ago_h=0.1, onset_in_h=0.0, lasts_h=48, ref_sent=ref)
    if not xml:
        raise HTTPException(422, "Paste CAP XML, upload a file or choose a fixture.")
    src.last_attempt_at = st.clock.now()
    res = ingest_cap(db, src, xml, st.clock, max_bytes=st.settings.max_cap_bytes)
    audit(db, st.clock, user.email, "cap.ingest", f"message:{res.message.id}", f"result={res.message.result} reasons={','.join(res.reasons)}", client_ip(request))
    eng = None
    if res.accepted:
        mailer, sms = providers(db, st.clock)
        eng = engine.evaluate(db, st.clock, mailer, sms, st.settings)
    cap_sources = list(db.scalars(select(Source).where(Source.adapter == "cap")))
    return _r(request, db, user, "ops_ingest.html", dict(cap_sources=cap_sources, fixtures=FIXTURES, result=res, engine_result=eng), "/ops/ingest")


@router.get("/pipeline", include_in_schema=False)
def pipeline(request: Request, db: Session = Depends(get_db), user: User = Depends(require_staff)):  # type: ignore[no-untyped-def]
    msgs = list(db.scalars(select(IngestedMessage).order_by(IngestedMessage.id.desc()).limit(40)))
    return _r(request, db, user, "ops_pipeline.html", dict(msgs=msgs), "/ops/pipeline")


@router.get("/deliveries", include_in_schema=False)
def deliveries(request: Request, db: Session = Depends(get_db), user: User = Depends(require_staff)):  # type: ignore[no-untyped-def]
    rows = list(db.scalars(select(Delivery).order_by(Delivery.id.desc()).limit(80)))
    return _r(request, db, user, "ops_deliveries.html", dict(rows=rows), "/ops/deliveries")


@router.post("/deliveries/{did}/retry", include_in_schema=False)
async def retry(did: int, request: Request, db: Session = Depends(get_db), user: User = Depends(require_staff)):  # type: ignore[no-untyped-def]
    st = state(request)
    await read_form(request)
    d = db.get(Delivery, did)
    if d is None:
        raise HTTPException(404)
    mailer, sms = providers(db, st.clock)
    ok = engine.manual_retry(db, d, st.clock, mailer, sms, st.settings)
    audit(db, st.clock, user.email, "delivery.retry", f"delivery:{did}", f"accepted={ok}", client_ip(request))
    request.session["flash"] = "Retry attempted." if ok else "Only failed or bounced deliveries can be retried."
    return RedirectResponse("/ops/deliveries", status_code=303)


@router.get("/moderation", include_in_schema=False)
def moderation(request: Request, db: Session = Depends(get_db), user: User = Depends(require_staff)):  # type: ignore[no-untyped-def]
    q = select(Observation).where(Observation.status == "unverified").order_by(Observation.created_at)
    rows = [o for o in db.scalars(q) if _can_moderate(user, o)]
    return _r(request, db, user, "ops_moderation.html", dict(rows=rows), "/ops/moderation")


@router.post("/moderation/{oid}", include_in_schema=False)
async def moderate(oid: int, request: Request, db: Session = Depends(get_db), user: User = Depends(require_staff)):  # type: ignore[no-untyped-def]
    st = state(request)
    form = await read_form(request)
    ob = db.get(Observation, oid)
    if ob is None:
        raise HTTPException(404)
    if not _can_moderate(user, ob):
        raise HTTPException(403, "This observation is outside your organisation's counties.")
    action = str(form.get("action", ""))
    if action not in ("review", "reject"):
        raise HTTPException(422, "Unknown action")
    ob.status = "reviewed" if action == "review" else "rejected"
    ob.reviewer_id = user.id
    ob.reviewed_at = st.clock.now()
    ob.review_note = str(form.get("note", ""))[:200]
    audit(db, st.clock, user.email, f"observation.{action}", f"observation:{oid}", ob.review_note, client_ip(request))
    request.session["flash"] = "Marked as reviewed (still unofficial)." if action == "review" else "Rejected."
    return RedirectResponse("/ops/moderation", status_code=303)


@router.get("/audit", include_in_schema=False)
def audit_page(request: Request, db: Session = Depends(get_db), user: User = Depends(require_staff)):  # type: ignore[no-untyped-def]
    from ..models import AuditLog

    rows = list(db.scalars(select(AuditLog).order_by(AuditLog.id.desc()).limit(100)))
    return _r(request, db, user, "ops_audit.html", dict(rows=rows, chain_ok=verify_chain(db)), "/ops/audit")


@router.get("/keys", include_in_schema=False)
def keys(request: Request, db: Session = Depends(get_db), user: User = Depends(require_staff)):  # type: ignore[no-untyped-def]
    q = select(ApiKey).order_by(ApiKey.id.desc())
    if user.role is not Role.ADMIN:
        q = q.where(ApiKey.org_id == user.org_id)
    return _r(request, db, user, "ops_keys.html", dict(keys=list(db.scalars(q)), scopes=SCOPES, new_key=request.session.pop("new_key", None)), "/ops/keys")


@router.post("/keys", include_in_schema=False)
async def keys_create(request: Request, db: Session = Depends(get_db), user: User = Depends(require_staff)):  # type: ignore[no-untyped-def]
    st = state(request)
    form = await read_form(request)
    action = str(form.get("action", "create"))
    if action == "revoke":
        k = db.get(ApiKey, int(str(form.get("id", "0")) or 0))
        if k is None or (user.role is not Role.ADMIN and k.org_id != user.org_id):
            raise HTTPException(404)
        k.revoked_at = st.clock.now()
        audit(db, st.clock, user.email, "apikey.revoke", f"apikey:{k.id}", "", client_ip(request))
        return RedirectResponse("/ops/keys", status_code=303)
    name = str(form.get("name", "")).strip()[:100]
    scopes = [s for s in form.getlist("scopes") if s in SCOPES]
    if not name or not scopes:
        raise HTTPException(422, "Name and at least one scope are required.")
    prefix = token_urlsafe(6).replace("-", "a").replace("_", "b")[:8]
    secret = token_urlsafe(32)
    k = ApiKey(name=name, prefix=prefix, key_hash=hash_token(secret, st.settings.secret_key), scopes=scopes, org_id=user.org_id, created_by=user.id, created_at=st.clock.now())
    db.add(k)
    db.flush()
    audit(db, st.clock, user.email, "apikey.create", f"apikey:{k.id}", f"scopes={','.join(scopes)}", client_ip(request))
    request.session["new_key"] = f"cpk_{prefix}_{secret}"  # shown once
    return RedirectResponse("/ops/keys", status_code=303)


@router.get("/sources", include_in_schema=False)
def sources_admin(request: Request, db: Session = Depends(get_db), user: User = Depends(require_admin)):  # type: ignore[no-untyped-def]
    now = state(request).clock.now()
    rows = [(s, source_health(s, now)) for s in db.scalars(select(Source).order_by(Source.id))]
    return _r(request, db, user, "ops_sources.html", dict(rows=rows, terms=[t.value for t in TermsStatus]), "/ops/sources")


@router.post("/sources/{sid}", include_in_schema=False)
async def sources_update(sid: str, request: Request, db: Session = Depends(get_db), user: User = Depends(require_admin)):  # type: ignore[no-untyped-def]
    st = state(request)
    form = await read_form(request)
    s = db.get(Source, sid)
    if s is None:
        raise HTTPException(404)
    changes = []
    enabled = bool(form.get("enabled"))
    if enabled != s.enabled:
        changes.append(f"enabled={enabled}")
        s.enabled = enabled
    live = bool(form.get("live_fetch_enabled"))
    if live != s.live_fetch_enabled:
        changes.append(f"live_fetch_enabled={live}")
        s.live_fetch_enabled = live
    mx = str(form.get("max_age_minutes", ""))
    if mx.isdigit() and 1 <= int(mx) <= 60 * 24 * 400 and int(mx) != s.max_age_minutes:
        changes.append(f"max_age_minutes={mx}")
        s.max_age_minutes = int(mx)
    if s.source_class is SourceClass.OFFICIAL_WARNING and "allowed_senders" in form:
        senders = [x.strip() for x in str(form.get("allowed_senders", "")).replace("\n", ",").split(",") if x.strip()][:20]
        if senders != s.allowed_senders:
            changes.append("allowed_senders changed")
            s.allowed_senders = senders
    audit(db, st.clock, user.email, "source.config", f"source:{sid}", "; ".join(changes) or "no change", client_ip(request))
    request.session["flash"] = f"Saved source {sid}."
    return RedirectResponse("/ops/sources", status_code=303)


@router.get("/content", include_in_schema=False)
def content_review(request: Request, db: Session = Depends(get_db), user: User = Depends(require_admin)):  # type: ignore[no-untyped-def]
    return _r(request, db, user, "ops_content.html", dict(items=list(db.scalars(select(GuidanceItem).order_by(GuidanceItem.id))),
                                                         contacts=list(db.scalars(select(EmergencyContact).order_by(EmergencyContact.id)))), "/ops/content")


@router.post("/content/guidance/{gid}", include_in_schema=False)
async def approve_guidance(gid: int, request: Request, db: Session = Depends(get_db), user: User = Depends(require_admin)):  # type: ignore[no-untyped-def]
    st = state(request)
    form = await read_form(request)
    g = db.get(GuidanceItem, gid)
    if g is None:
        raise HTTPException(404)
    reviewer, citation = str(form.get("reviewer", "")).strip()[:120], str(form.get("citation", "")).strip()[:300]
    if str(form.get("action")) == "approve":
        if not reviewer or not citation:
            raise HTTPException(422, "A named reviewer and a citation are required to approve.")
        g.reviewer, g.citation, g.citation_url = reviewer, citation, str(form.get("citation_url", ""))[:300]
        g.status, g.reviewed_on = "approved", st.clock.now()
    else:
        g.status, g.reviewed_on = "draft", None
    audit(db, st.clock, user.email, f"guidance.{g.status}", f"guidance:{gid}", reviewer, client_ip(request))
    return RedirectResponse("/ops/content", status_code=303)


@router.post("/content/contact/{cid}", include_in_schema=False)
async def verify_contact(cid: int, request: Request, db: Session = Depends(get_db), user: User = Depends(require_admin)):  # type: ignore[no-untyped-def]
    st = state(request)
    form = await read_form(request)
    c = db.get(EmergencyContact, cid)
    if c is None:
        raise HTTPException(404)
    cite = str(form.get("source_citation", "")).strip()[:300]
    number = str(form.get("number", "")).strip()[:40]
    if not cite or not number:
        raise HTTPException(422, "A number and a named official source are required to verify a contact.")
    c.number, c.source_citation, c.source_url, c.verified, c.status = number, cite, str(form.get("source_url", ""))[:300], True, "approved"
    audit(db, st.clock, user.email, "contact.verify", f"contact:{cid}", cite, client_ip(request))
    return RedirectResponse("/ops/content", status_code=303)


@router.get("/users", include_in_schema=False)
def users(request: Request, db: Session = Depends(get_db), user: User = Depends(require_admin)):  # type: ignore[no-untyped-def]
    return _r(request, db, user, "ops_users.html", dict(rows=list(db.scalars(select(User).order_by(User.id))), orgs=list(db.scalars(select(Organization))),
                                                       roles=[r.value for r in Role]), "/ops/users")


@router.post("/users/{uid}", include_in_schema=False)
async def users_update(uid: int, request: Request, db: Session = Depends(get_db), user: User = Depends(require_admin)):  # type: ignore[no-untyped-def]
    st = state(request)
    form = await read_form(request)
    u = db.get(User, uid)
    if u is None:
        raise HTTPException(404)
    if u.id == user.id:
        raise HTTPException(422, "You cannot change your own role or status.")
    role = str(form.get("role", u.role.value))
    if role not in {r.value for r in Role}:
        raise HTTPException(422, "Unknown role")
    new_role = Role(role)
    if new_role in (Role.OPERATOR, Role.ADMIN) and not u.is_privileged:
        u.totp_enabled, u.totp_secret = False, None  # must enrol TOTP at next sign-in
    u.role = new_role
    org = str(form.get("org_id", ""))
    u.org_id = int(org) if org.isdigit() else None
    u.active = bool(form.get("active"))
    audit(db, st.clock, user.email, "user.update", f"user:{uid}", f"role={u.role.value} active={u.active} org={u.org_id}", client_ip(request))
    return RedirectResponse("/ops/users", status_code=303)


_ = datetime
