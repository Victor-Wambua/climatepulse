"""JSON API (OpenAPI at /api/openapi.json, docs at /api/docs).

Public read endpoints are rate-limited and carry provenance on every item. The notification endpoints need an API key
(``Authorization: Bearer cpk_...`` or ``X-API-Key``) with the right scope. API keys never use cookies, so CSRF does not apply.
"""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Header, HTTPException, Request
from pydantic import BaseModel, Field
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from ..audit import audit
from ..crypto import hash_token
from ..delivery_runner import dispatch_alert_now, providers
from ..domain import ALERT_CLASS_LABEL, Hazard, Voice
from ..history import HistoryError, compute_comparison
from ..models import Alert, ApiKey, Delivery, Place, Risk, Source, Subscription
from ..stale import source_health
from ..subs import SubInput, create_subscription
from ..alerts import manual_retry, queue_test_message
from . import views
from .deps import client_ip, get_db, rate_limit, state

router = APIRouter(prefix="/api/v1", tags=["climatepulse"])


class PlaceOut(BaseModel):
    id: str
    name: str
    kind: str
    parent_id: str | None
    region: str


class RiskOut(BaseModel):
    ref: str
    source_class: str = Field(description="official_warning | forecast_guidance | community_observation")
    voice: str = Field(description="Presentation voice. 'official' ONLY for validated CAP warnings.")
    label: str
    hazard: str
    level: int
    level_name: str
    title: str
    source: str
    attribution: str
    issuer: str
    published_at: str
    valid_from: str
    valid_to: str
    coverage: str
    certainty: str
    uncertainty: str
    stale: bool
    data_class: str
    synthetic: bool
    not_an_official_warning: bool


class SubscriptionIn(BaseModel):
    place_id: str
    hazards: list[str] = Field(min_length=1)
    min_level: int = Field(1, ge=1, le=4)
    channels: list[str] = Field(min_length=1)
    email: str = ""
    phone: str = ""
    language: str = "en"
    digest_optin: bool = False
    quiet_start: int | None = Field(None, ge=0, le=23)
    quiet_end: int | None = Field(None, ge=0, le=23)
    consent_obtained: bool = Field(description="The caller attests it holds the subscriber's explicit consent.")


class SubscriptionOut(BaseModel):
    id: int
    place_id: str
    hazards: list[str]
    min_level: int
    channels: list[str]
    language: str
    digest_optin: bool
    active: bool


class DeliveryOut(BaseModel):
    id: int
    channel: str
    status: str
    attempts: int
    reason: str
    idempotency_key: str


class AlertOut(BaseModel):
    id: int
    alert_class: str
    label: str
    subject: str
    place_id: str | None
    hazard: str
    level: int
    created_at: str


def risk_out(r: Risk, now) -> RiskOut:  # type: ignore[no-untyped-def]
    voice = r.voice
    from ..domain import LEVEL_NAME

    return RiskOut(
        ref=r.ref, source_class=r.source_class.value, voice=voice.value,
        label="Official warning" if voice is Voice.OFFICIAL else "Forecast guidance: not an official warning",
        hazard=r.hazard.value, level=r.level, level_name=LEVEL_NAME[r.level], title=r.title, source=r.source.name, attribution=r.source.attribution,
        issuer=r.issuer, published_at=r.published_at.isoformat(), valid_from=r.valid_from.isoformat(), valid_to=r.valid_to.isoformat(),
        coverage=r.coverage_text, certainty=r.certainty, uncertainty=r.uncertainty, stale=source_health(r.source, now).is_stale,
        data_class=r.data_class, synthetic=r.is_synthetic, not_an_official_warning=voice is not Voice.OFFICIAL,
    )


def api_key(scope: str):  # type: ignore[no-untyped-def]
    def dep(request: Request, db: Session = Depends(get_db), authorization: Annotated[str | None, Header()] = None,
            x_api_key: Annotated[str | None, Header()] = None) -> ApiKey:
        raw = x_api_key or (authorization[7:] if authorization and authorization.lower().startswith("bearer ") else None)
        st = state(request)
        rate_limit(request, "api-auth", 120, 60)
        if not raw or not raw.startswith("cpk_") or raw.count("_") < 2:
            raise HTTPException(401, "API key required.", headers={"WWW-Authenticate": "Bearer"})
        _, prefix, secret = raw.split("_", 2)
        k = db.scalar(select(ApiKey).where(ApiKey.prefix == prefix))
        if k is None or k.revoked_at is not None or k.key_hash != hash_token(secret, st.settings.secret_key):
            raise HTTPException(401, "Invalid or revoked API key.", headers={"WWW-Authenticate": "Bearer"})
        if scope not in (k.scopes or []):
            raise HTTPException(403, f"API key lacks scope {scope}.")
        k.last_used_at = st.clock.now()
        return k

    return dep


@router.get("/places", response_model=list[PlaceOut], summary="Search counties and subcounties")
def places(request: Request, q: str = "", db: Session = Depends(get_db)):  # type: ignore[no-untyped-def]
    rate_limit(request, "api-public", 120, 60)
    stmt = select(Place).order_by(Place.kind, Place.name).limit(8)
    if q.strip():
        like = f"%{q.strip().lower()[:40]}%"
        stmt = select(Place).where(or_(Place.name.ilike(like), Place.region.ilike(like))).order_by(Place.kind, Place.name).limit(8)
    return [PlaceOut(id=p.id, name=p.name, kind=p.kind, parent_id=p.parent_id, region=p.region) for p in db.scalars(stmt)]


@router.get("/places/{place_id}/risks", response_model=list[RiskOut], summary="Active risks for a place, with provenance")
def place_risks(place_id: str, request: Request, window: str = "72", layer: str = "all", db: Session = Depends(get_db)):  # type: ignore[no-untyped-def]
    rate_limit(request, "api-public", 120, 60)
    p = db.get(Place, place_id)
    if p is None:
        raise HTTPException(404, "Unknown place.")
    now = state(request).clock.now()
    risks = views.active_risks(db, now, views.WINDOWS.get(window, 72), layer if layer in {h.value for h in Hazard} else "all")
    county = p.parent_id or p.id
    return [risk_out(r, now) for r in sorted(risks, key=lambda r: (-r.level, r.ref)) if county in (r.place_ids or [])]


@router.get("/places/{place_id}/conditions", summary="Latest forecast snapshot with source, run time and staleness")
def conditions(place_id: str, request: Request, db: Session = Depends(get_db)) -> dict:  # type: ignore[type-arg]
    rate_limit(request, "api-public", 120, 60)
    p = db.get(Place, place_id)
    if p is None:
        raise HTTPException(404, "Unknown place.")
    now = state(request).clock.now()
    snap, health = views.conditions_for(db, db.get(Place, p.parent_id or p.id), now)  # type: ignore[arg-type]
    if snap is None or health is None:
        return {"available": False, "reason": "No forecast retrieved for this place."}
    return {"available": True, "class": "forecast_guidance", "source": snap.source.name, "attribution": snap.source.attribution, "data_class": snap.source.data_class,
            "model_run_at": snap.model_run_at.isoformat(), "retrieved_at": snap.retrieved_at.isoformat(), "stale": health.is_stale, "current": snap.current, "daily": snap.daily}


@router.get("/sources", summary="Source catalogue with licence/terms status and health")
def sources(request: Request, db: Session = Depends(get_db)) -> list[dict]:  # type: ignore[type-arg]
    rate_limit(request, "api-public", 120, 60)
    now = state(request).clock.now()
    return [{"id": s.id, "name": s.name, "class": s.source_class.value, "enabled": s.enabled, "terms_status": s.terms_status.value, "terms_note": s.terms_note,
             "attribution": s.attribution, "cadence": s.cadence, "max_age_minutes": s.max_age_minutes, "health": h.state,
             "last_success_at": s.last_success_at.isoformat() if s.last_success_at else None, "synthetic": s.is_synthetic} for s, h in views.source_rows(db, now)]


@router.get("/history", summary="Reproducible rainfall comparison (returns checksum)")
def history(request: Request, place: str, season: str = "OND", year: int = 2026, compare: str = "average", db: Session = Depends(get_db)) -> dict:  # type: ignore[type-arg]
    rate_limit(request, "api-public", 60, 60)
    try:
        r = compute_comparison(db, dataset="SYNTHETIC-CHIRPS-STYLE", version="synthetic-v1", place_id=place, season=season, year=year,
                               compare=compare if compare == "average" or compare.isdigit() else "average", record=False)
    except HistoryError as exc:
        raise HTTPException(404, str(exc)) from exc
    return {"params": r.params, "series": r.series, "baseline": r.baseline, "p10": r.p10, "p90": r.p90, "pct_of_baseline": r.pct_of_baseline, "verdict": r.verdict,
            "inputs_hash": r.inputs_hash, "checksum": r.checksum, "method_version": "rain-compare-v1", "data_class": "synthetic test data", "impacts": r.impacts}


def _sub_out(s: Subscription) -> SubscriptionOut:
    return SubscriptionOut(id=s.id, place_id=s.place_id, hazards=s.hazards, min_level=s.min_level, channels=s.channels, language=s.language, digest_optin=s.digest_optin, active=s.active)


@router.post("/subscriptions", response_model=SubscriptionOut, status_code=201, summary="Create a location subscription (scope notifications:write)")
def create_sub(body: SubscriptionIn, request: Request, key: ApiKey = Depends(api_key("notifications:write")), db: Session = Depends(get_db)):  # type: ignore[no-untyped-def]
    st = state(request)
    rate_limit(request, "api-write", 60, 60, ident=str(key.id))
    inp = SubInput(place_id=body.place_id, hazards=body.hazards, min_level=body.min_level, channels=body.channels, email=body.email, phone=body.phone,
                   language=body.language, digest_optin=body.digest_optin, quiet_start=body.quiet_start, quiet_end=body.quiet_end, consent=body.consent_obtained)
    sub, _token, errors = create_subscription(db, st.clock, inp, st.settings.secret_key)
    if errors or sub is None:
        raise HTTPException(422, errors)
    alert = queue_test_message(db, sub, st.clock)
    dispatch_alert_now(db, alert, st.clock, st.settings)
    audit(db, st.clock, f"apikey:{key.prefix}", "subscription.create", f"subscription:{sub.id}", f"place={sub.place_id}", client_ip(request))
    return _sub_out(sub)


@router.get("/subscriptions/{sid}", response_model=SubscriptionOut, summary="Get a subscription")
def get_sub(sid: int, key: ApiKey = Depends(api_key("notifications:write")), db: Session = Depends(get_db)):  # type: ignore[no-untyped-def]
    s = db.get(Subscription, sid)
    if s is None:
        raise HTTPException(404)
    return _sub_out(s)


@router.delete("/subscriptions/{sid}", status_code=204, summary="Delete a subscription")
def delete_sub(sid: int, request: Request, key: ApiKey = Depends(api_key("notifications:write")), db: Session = Depends(get_db)) -> None:
    s = db.get(Subscription, sid)
    if s is None:
        raise HTTPException(404)
    for d in db.scalars(select(Delivery).where(Delivery.subscription_id == sid)):
        d.subscription_id = None
    audit(db, state(request).clock, f"apikey:{key.prefix}", "subscription.delete", f"subscription:{sid}", "", client_ip(request))
    db.delete(s)


@router.get("/alerts", response_model=list[AlertOut], summary="Alert history (scope alerts:read)")
def list_alerts(place_id: str | None = None, limit: int = 50, key: ApiKey = Depends(api_key("alerts:read")), db: Session = Depends(get_db)):  # type: ignore[no-untyped-def]
    q = select(Alert).order_by(Alert.created_at.desc()).limit(min(max(limit, 1), 200))
    if place_id:
        q = q.where(Alert.place_id == place_id)
    return [AlertOut(id=a.id, alert_class=a.alert_class.value, label=ALERT_CLASS_LABEL[a.alert_class], subject=a.subject, place_id=a.place_id, hazard=a.hazard,
                     level=a.level, created_at=a.created_at.isoformat()) for a in db.scalars(q)]


@router.get("/alerts/{aid}/deliveries", response_model=list[DeliveryOut], summary="Delivery status per channel (no recipient data)")
def alert_deliveries(aid: int, key: ApiKey = Depends(api_key("alerts:read")), db: Session = Depends(get_db)):  # type: ignore[no-untyped-def]
    a = db.get(Alert, aid)
    if a is None:
        raise HTTPException(404)
    return [DeliveryOut(id=d.id, channel=d.channel, status=d.status.value, attempts=d.attempts, reason=d.reason, idempotency_key=d.idempotency_key) for d in a.deliveries]


@router.post("/alerts/{aid}/retry", summary="Retry failed/bounced deliveries of an alert (scope notifications:write)")
def retry_alert(aid: int, request: Request, key: ApiKey = Depends(api_key("notifications:write")), db: Session = Depends(get_db)) -> dict[str, int]:
    st = state(request)
    a = db.get(Alert, aid)
    if a is None:
        raise HTTPException(404)
    mailer, sms = providers(db, st.clock)
    n = sum(1 for d in a.deliveries if manual_retry(db, d, st.clock, mailer, sms, st.settings))
    audit(db, st.clock, f"apikey:{key.prefix}", "alert.retry", f"alert:{aid}", f"retried={n}", client_ip(request))
    return {"retried": n}


_ = Source
