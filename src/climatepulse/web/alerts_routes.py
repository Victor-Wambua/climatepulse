"""Subscriptions, subscriber self-service (token link), and public alert history."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import JSONResponse, RedirectResponse
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..alerts import queue_test_message
from ..audit import audit
from ..crypto import hash_token
from ..delivery_runner import dispatch_alert_now
from ..domain import ALERT_CLASS_LABEL, DeliveryStatus, Hazard
from ..models import Alert, Delivery, Place, Subscription, User
from ..subs import SubInput, create_subscription
from . import views
from .deps import client_ip, current_user, get_db, rate_limit, read_form, state
from .render import render

router = APIRouter()


def _intlist(form, key):  # type: ignore[no-untyped-def]
    return [str(v) for v in form.getlist(key)]


def _hour(v: str) -> int | None:
    return int(v) if v.strip().isdigit() else None


@router.get("/alerts", include_in_schema=False)
def alerts_home(request: Request, db: Session = Depends(get_db), user: User | None = Depends(current_user)):  # type: ignore[no-untyped-def]
    county, sub = views.resolve_place(db, request.query_params.get("county") or request.cookies.get("cp_county"), None)
    subs = list(db.scalars(select(Subscription).where(Subscription.user_id == user.id, Subscription.active.is_(True)))) if user else []
    return render(request, "alerts.html", dict(subs=subs, tab="subs"), db=db, user=user, active="alerts", county=county, sub=sub)


@router.get("/alerts/new", include_in_schema=False)
def alerts_new(request: Request, db: Session = Depends(get_db), user: User | None = Depends(current_user)):  # type: ignore[no-untyped-def]
    county, sub = views.resolve_place(db, request.query_params.get("county") or request.cookies.get("cp_county"), request.query_params.get("sub"))
    return render(request, "alert_new.html", dict(errors={}, v=dict(hazards=[], channels=["email"], min_level=1, place=(sub or county).id), tab="new",
                                                  hazard_opts=views.hazard_options()), db=db, user=user, active="alerts", county=county, sub=sub)


@router.post("/alerts/new", include_in_schema=False)
async def alerts_create(request: Request, db: Session = Depends(get_db), user: User | None = Depends(current_user)):  # type: ignore[no-untyped-def]
    st = state(request)
    form = await read_form(request)
    rate_limit(request, "subscribe", 10, 3600)
    place_id = str(form.get("sub") or form.get("county") or "")
    inp = SubInput(
        place_id=place_id, hazards=_intlist(form, "hazards"), min_level=int(form["min_level"]) if str(form.get("min_level", "")).isdigit() else 0,
        channels=_intlist(form, "channels"), email=str(form.get("email", "")), phone=str(form.get("phone", "")).replace(" ", ""),
        language=str(form.get("language", "en")), digest_optin=bool(form.get("digest")), quiet_start=_hour(str(form.get("quiet_start", ""))),
        quiet_end=_hour(str(form.get("quiet_end", ""))), consent=bool(form.get("consent")), user_id=user.id if user else None,
    )
    sub, token, errors = create_subscription(db, st.clock, inp, st.settings.secret_key)
    if errors or sub is None:
        county, subp = views.resolve_place(db, str(form.get("county", "")) or None, str(form.get("sub", "")) or None)
        return render(request, "alert_new.html", dict(errors=errors, tab="new", hazard_opts=views.hazard_options(),
                                                      v=dict(hazards=inp.hazards, channels=inp.channels, min_level=inp.min_level or 1, place=place_id, email=inp.email,
                                                             phone=inp.phone, digest=inp.digest_optin, quiet_start=form.get("quiet_start", ""), quiet_end=form.get("quiet_end", ""),
                                                             language=inp.language)),
                      db=db, user=user, active="alerts", county=county, sub=subp, status=422)
    alert = queue_test_message(db, sub, st.clock)
    dispatch_alert_now(db, alert, st.clock, st.settings)
    audit(db, st.clock, user.email if user else "anonymous", "subscription.create", f"subscription:{sub.id}", f"place={sub.place_id}", client_ip(request))
    request.session["flash"] = "Subscription added. A TEST message was sent through the sandbox mailer (no real email or SMS leaves this system)."
    return RedirectResponse(f"/alerts/manage/{token}", status_code=303)


def _sub_by_token(db: Session, request: Request, token: str) -> Subscription:
    h = hash_token(token, state(request).settings.secret_key)
    sub = db.scalar(select(Subscription).where(Subscription.manage_token_hash == h))
    if sub is None:
        raise HTTPException(404, "Subscription not found.")
    return sub


@router.get("/alerts/manage/{token}", include_in_schema=False)
def manage(token: str, request: Request, db: Session = Depends(get_db), user: User | None = Depends(current_user)):  # type: ignore[no-untyped-def]
    rate_limit(request, "manage", 60, 600)
    sub = _sub_by_token(db, request, token)
    dels = list(db.scalars(select(Delivery).where(Delivery.subscription_id == sub.id).order_by(Delivery.id.desc()).limit(50)))
    county, subp = views.resolve_place(db, sub.place.parent_id or sub.place_id, sub.place_id if sub.place.parent_id else None)
    return render(request, "manage.html", dict(s=sub, dels=dels, token=token, tab="subs", class_label=ALERT_CLASS_LABEL), db=db, user=user, active="alerts", county=county, sub=subp)


@router.get("/alerts/manage/{token}/export.json", include_in_schema=False)
def manage_export(token: str, request: Request, db: Session = Depends(get_db)):  # type: ignore[no-untyped-def]
    sub = _sub_by_token(db, request, token)
    dels = list(db.scalars(select(Delivery).where(Delivery.subscription_id == sub.id)))
    return JSONResponse({
        "subscription": {"place": sub.place_id, "hazards": sub.hazards, "min_level": sub.min_level, "channels": sub.channels, "email": sub.email,
                         "phone": sub.phone, "language": sub.language, "digest_optin": sub.digest_optin, "consent_at": sub.consent_at.isoformat(),
                         "created_at": sub.created_at.isoformat()},
        "deliveries": [{"alert_id": d.alert_id, "channel": d.channel, "status": d.status.value, "attempts": d.attempts, "created_at": d.created_at.isoformat()} for d in dels],
    }, headers={"Content-Disposition": 'attachment; filename="my-climatepulse-data.json"', "Cache-Control": "no-store"})


@router.post("/alerts/manage/{token}/delete", include_in_schema=False)
async def manage_delete(token: str, request: Request, db: Session = Depends(get_db)):  # type: ignore[no-untyped-def]
    st = state(request)
    form = await read_form(request)
    sub = _sub_by_token(db, request, token)
    if str(form.get("confirm", "")) != "DELETE":
        raise HTTPException(422, 'Type DELETE to confirm.')
    for d in db.scalars(select(Delivery).where(Delivery.subscription_id == sub.id)):
        d.subscription_id = None
        if d.status in (DeliveryStatus.QUEUED, DeliveryStatus.HELD, DeliveryStatus.FAILED):
            d.status = DeliveryStatus.SUPPRESSED
            d.reason = "Subscription deleted by subscriber"
    audit(db, st.clock, "subscriber", "subscription.delete", f"subscription:{sub.id}", "", client_ip(request))
    db.delete(sub)
    request.session["flash"] = "Your subscription and contact details were deleted."
    return RedirectResponse("/alerts", status_code=303)


@router.get("/alerts/history", include_in_schema=False)
def alerts_history(request: Request, db: Session = Depends(get_db), user: User | None = Depends(current_user)):  # type: ignore[no-untyped-def]
    county, sub = views.resolve_place(db, request.query_params.get("county") or request.cookies.get("cp_county"), None)
    show_all = request.query_params.get("all") == "1"
    q = select(Alert).order_by(Alert.created_at.desc()).limit(60)
    if not show_all:
        q = select(Alert).where((Alert.place_id == county.id) | (Alert.place_id.is_(None))).order_by(Alert.created_at.desc()).limit(60)
    rows = []
    for a in db.scalars(q):
        counts = dict(db.execute(select(Delivery.status, func.count()).where(Delivery.alert_id == a.id).group_by(Delivery.status)).all())
        rows.append((a, {k.value: v for k, v in counts.items()}))
    return render(request, "alert_history.html", dict(rows=rows, tab="history", show_all=show_all, Hazard=Hazard), db=db, user=user, active="alerts", county=county, sub=sub)


@router.get("/places/{pid}", include_in_schema=False)
def place_redirect(pid: str, db: Session = Depends(get_db)):  # type: ignore[no-untyped-def]
    p = db.get(Place, pid)
    if p is None:
        raise HTTPException(404)
    return RedirectResponse(f"/map?county={p.parent_id or p.id}&sub={p.id if p.parent_id else ''}", status_code=303)
