"""Public, server-rendered pages: map/location, sector views, history, prepare, community, sources, setup, settings."""

from __future__ import annotations

import re
from datetime import timedelta

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import FileResponse, PlainTextResponse, RedirectResponse, Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..audit import audit
from ..content import precautions_for
from ..domain import Hazard, Role, SourceClass, Voice
from ..history import HistoryError, compute_comparison, to_csv
from ..models import EmergencyContact, GuidanceItem, HistoricalRainfall, Observation, Place, Risk, Source, User
from ..stale import source_health
from ..uploads import UploadError, store_photo
from . import views
from .deps import client_ip, current_user, get_db, rate_limit, read_form, state
from .render import render

router = APIRouter()

HIST_DATASET = ("SYNTHETIC-CHIRPS-STYLE", "synthetic-v1")
SECTORS = [("farmer", "Farmer"), ("school", "School"), ("business", "Business"), ("community", "Community")]
OBS_KINDS = {"flooded_road": "Flooded road", "river_level": "River level", "heavy_rain": "Heavy rain now", "strong_wind": "Strong wind / damage",
             "dry_water_point": "Dry water point", "other": "Other"}
PII = re.compile(r"\d[\d\s\-]{7,}\d")


def _place(request: Request, db: Session) -> tuple[Place, Place | None]:
    q = request.query_params
    if q.get("near"):
        try:
            la, lo = (float(x) for x in q["near"].split(",")[:2])
            from ..geo import haversine_km

            best = min(db.scalars(select(Place).where(Place.kind == "county")), key=lambda c: haversine_km((c.lat, c.lon), (la, lo)))
            return best, None
        except (ValueError, TypeError):
            pass
    county = q.get("county") or request.cookies.get("cp_county")
    sub = q.get("sub") if "county" in q else request.cookies.get("cp_sub")
    return views.resolve_place(db, county, sub)


def _remember(resp: Response, county: Place, sub: Place | None) -> Response:
    resp.set_cookie("cp_county", county.id, max_age=31536000, samesite="lax", httponly=True)
    resp.set_cookie("cp_sub", sub.id if sub else "", max_age=31536000, samesite="lax", httponly=True)
    return resp


@router.get("/", include_in_schema=False)
def home() -> RedirectResponse:
    return RedirectResponse("/map", status_code=303)


@router.get("/map", include_in_schema=False)
def map_page(request: Request, db: Session = Depends(get_db), user: User | None = Depends(current_user)):  # type: ignore[no-untyped-def]
    st = state(request)
    now = st.clock.now()
    county, sub = _place(request, db)
    win = request.query_params.get("window", "72")
    win = win if win in views.WINDOWS else "72"
    layer = request.query_params.get("layer", "all")
    layer = layer if layer in {h.value for h in Hazard} else "all"
    lite = request.query_params.get("lite") == "1" or request.cookies.get("cp_lite") == "1"
    risks = views.active_risks(db, now, views.WINDOWS[win], layer)
    rows = views.county_rows(db, now, views.WINDOWS[win], layer, risks)
    off, gd = views.risks_for_county(risks, county.id)
    cards_off = [views.make_card(db, r, now) for r in off]
    cards_gd = [views.make_card(db, r, now) for r in gd]
    snap, snap_health = views.conditions_for(db, county, now)
    obs = views.community_for(db, county.id)
    any_stale = any(c.stale for c in cards_off + cards_gd) or bool(snap_health and snap_health.is_stale)
    top = max((r.level for r in off), default=0)
    # map overlays: official polygons (solid, hatched) and guidance zones (dashed)
    all_off = [r for r in risks if r.voice is Voice.OFFICIAL]
    all_gd = [r for r in risks if r.voice is Voice.GUIDANCE]
    polys = [r for r in all_off if r.geometry.get("polygons")]
    zones = []
    cmap = {p.id: p for p in db.scalars(select(Place).where(Place.kind == "county"))}
    for r in all_gd:
        ps = [cmap[i] for i in r.place_ids if i in cmap]
        if ps:
            zones.append((r, [p.lat for p in ps], [p.lon for p in ps]))
    ctx = dict(win=win, layer=layer, lite=lite, windows=views.WINDOWS, window_label=views.WINDOW_LABEL, rows=rows, cards_off=cards_off,
               cards_gd=cards_gd, snap=snap, snap_health=snap_health, obs=obs, any_stale=any_stale, top=top, polys=polys, zones=zones,
               hazards=views.hazard_options(), gaps=views.data_gaps(county, sub, off, snap), selected=county.id,
               health_cap=[(s, h) for s, h in views.source_rows(db, now) if s.adapter == "cap" and s.enabled],
               sources=views.source_rows(db, now))
    resp = render(request, "map.html", ctx, db=db, user=user, active="map", county=county, sub=sub, wide=True)
    return _remember(resp, county, sub)


@router.get("/sector/{sector}", include_in_schema=False)
def sector_page(sector: str, request: Request, db: Session = Depends(get_db), user: User | None = Depends(current_user)):  # type: ignore[no-untyped-def]
    if sector not in dict(SECTORS):
        raise HTTPException(404)
    now = state(request).clock.now()
    county, sub = _place(request, db)
    risks = views.active_risks(db, now, 168)
    off, gd = views.risks_for_county(risks, county.id)
    cards = [views.make_card(db, r, now, sector) for r in off]
    gcards = [views.make_card(db, r, now, sector) for r in gd]
    # School verdict from OFFICIAL warnings only (never guidance): None / Take care / Avoid
    wet = [r for r in off if r.hazard in (Hazard.RAIN, Hazard.FLOOD, Hazard.STORM, Hazard.HEAT, Hazard.WIND) and r.valid_from <= now + timedelta(hours=24)]
    verdict = "Avoid" if any(r.level >= 3 for r in wet) else ("Take care" if wet else "None")
    snap, snap_health = views.conditions_for(db, county, now)
    outlook = None
    if sector == "farmer":
        try:
            outlook = compute_comparison(db, dataset=HIST_DATASET[0], version=HIST_DATASET[1], place_id=county.id, season="OND", year=2026, record=False)
        except HistoryError:
            outlook = None
    corridors = []
    if sector == "business":
        rows = views.county_rows(db, now, 168, "all", risks)
        corridors = sorted((r for r in rows if r.official_level or r.guidance_level), key=lambda r: (-r.official_level, -r.guidance_level))[:10]
    obs = views.community_for(db, county.id)
    ctx = dict(sector=sector, sectors=SECTORS, cards=cards, gcards=gcards, verdict=verdict, snap=snap, snap_health=snap_health, outlook=outlook,
               corridors=corridors, obs=obs, precautions=[p for h in Hazard for p in precautions_for(db, h.value, sector) if h.value in {r.hazard.value for r in off + gd}])
    resp = render(request, "sector.html", ctx, db=db, user=user, active="sector", county=county, sub=sub)
    return _remember(resp, county, sub)


@router.get("/history", include_in_schema=False)
def history_page(request: Request, db: Session = Depends(get_db), user: User | None = Depends(current_user)):  # type: ignore[no-untyped-def]
    st = state(request)
    q = request.query_params
    place_id = q.get("place") or request.cookies.get("cp_county") or "kisumu"
    season = q.get("season", "OND")
    compare = q.get("compare", "average")
    year = int(q["year"]) if q.get("year", "").isdigit() else 2026
    error, res = None, None
    have = set(db.scalars(select(HistoricalRainfall.place_id).distinct()))
    avail = [p for p in db.scalars(select(Place).where(Place.kind == "county").order_by(Place.name)) if p.id in have]
    try:
        res = compute_comparison(db, dataset=HIST_DATASET[0], version=HIST_DATASET[1], place_id=place_id, season=season, year=year,
                                 compare=compare if (compare == "average" or compare.isdigit()) else "average", now=st.clock.now())
    except HistoryError as exc:
        error = str(exc)
    county, sub = views.resolve_place(db, place_id, None)
    ctx = dict(res=res, error=error, place_id=place_id, season=season, compare=compare, year=year, avail=avail, src=db.get(Source, "synthetic-rainfall"))
    return render(request, "history.html", ctx, db=db, user=user, active="history", county=county, sub=sub)


@router.get("/history.csv", include_in_schema=False)
def history_csv(request: Request, db: Session = Depends(get_db)):  # type: ignore[no-untyped-def]
    q = request.query_params
    compare = q.get("compare", "average")
    try:
        res = compute_comparison(db, dataset=HIST_DATASET[0], version=HIST_DATASET[1], place_id=q.get("place", "kisumu"), season=q.get("season", "OND"),
                                 year=int(q["year"]) if q.get("year", "").isdigit() else 2026,
                                 compare=compare if (compare == "average" or compare.isdigit()) else "average", record=False)
    except HistoryError as exc:
        raise HTTPException(404, str(exc)) from exc
    return PlainTextResponse(to_csv(res), media_type="text/csv", headers={"Content-Disposition": 'attachment; filename="climatepulse-history.csv"'})


@router.get("/prepare", include_in_schema=False)
def prepare_page(request: Request, db: Session = Depends(get_db), user: User | None = Depends(current_user)):  # type: ignore[no-untyped-def]
    county, sub = _place(request, db)
    items = list(db.scalars(select(GuidanceItem).order_by(GuidanceItem.hazard, GuidanceItem.sector, GuidanceItem.id)))
    contacts = list(db.scalars(select(EmergencyContact).order_by(EmergencyContact.scope, EmergencyContact.id)))
    grouped: dict[str, list[GuidanceItem]] = {}
    for it in items:
        grouped.setdefault(it.hazard, []).append(it)
    return render(request, "prepare.html", dict(grouped=grouped, contacts=contacts), db=db, user=user, active="prepare", county=county, sub=sub)


@router.get("/sources", include_in_schema=False)
def sources_page(request: Request, db: Session = Depends(get_db), user: User | None = Depends(current_user)):  # type: ignore[no-untyped-def]
    now = state(request).clock.now()
    county, sub = _place(request, db)
    return render(request, "sources.html", dict(sources=views.source_rows(db, now), class_label=views.class_label), db=db, user=user, active="sources", county=county, sub=sub)


@router.get("/community", include_in_schema=False)
def community_page(request: Request, db: Session = Depends(get_db), user: User | None = Depends(current_user)):  # type: ignore[no-untyped-def]
    county, sub = _place(request, db)
    scope = request.query_params.get("all") == "1"
    q = select(Observation).where(Observation.status != "rejected").order_by(Observation.created_at.desc()).limit(40)
    if not scope:
        q = select(Observation).where(Observation.status != "rejected", (Observation.place_id == county.id) | Observation.place_id.like(f"{county.id}:%")).order_by(Observation.created_at.desc()).limit(40)
    return render(request, "community.html", dict(obs=list(db.scalars(q)), kinds=OBS_KINDS, show_all=scope), db=db, user=user, active="community", county=county, sub=sub)


@router.get("/community/new", include_in_schema=False)
def community_new_form(request: Request, db: Session = Depends(get_db), user: User | None = Depends(current_user)):  # type: ignore[no-untyped-def]
    county, sub = _place(request, db)
    return render(request, "community_new.html", dict(kinds=OBS_KINDS, errors={}, values={}, max_mb=state(request).settings.max_upload_bytes // (1024 * 1024)),
                  db=db, user=user, active="community", county=county, sub=sub)


@router.post("/community/new", include_in_schema=False)
async def community_new_submit(request: Request, db: Session = Depends(get_db), user: User | None = Depends(current_user)):  # type: ignore[no-untyped-def]
    st = state(request)
    form = await read_form(request)
    rate_limit(request, "observation", 6, 3600)
    errors: dict[str, str] = {}
    place = db.get(Place, str(form.get("place", "")))
    if place is None:
        errors["place"] = "Choose a county."
    kind = str(form.get("kind", ""))
    if kind not in OBS_KINDS:
        errors["kind"] = "Choose what you saw."
    text = " ".join(str(form.get("text", "")).split())
    if not (10 <= len(text) <= 280):
        errors["text"] = "Write between 10 and 280 characters."
    elif PII.search(text):
        errors["text"] = "Please remove phone numbers or ID numbers. Do not include personal details."
    photo = form.get("photo")
    photo_name = None
    data = b""
    if photo is not None and getattr(photo, "filename", ""):
        if user is None:
            errors["photo"] = "Sign in to attach a photo."
        else:
            data = await photo.read(st.settings.max_upload_bytes + 1)
            try:
                from ..uploads import sanitize_image

                sanitize_image(data, st.settings.max_upload_bytes)
            except UploadError as exc:
                errors["photo"] = str(exc)
    if errors:
        county, sub = views.resolve_place(db, str(form.get("place", "")) or None, None)
        return render(request, "community_new.html", dict(kinds=OBS_KINDS, errors=errors, values=dict(form), max_mb=st.settings.max_upload_bytes // (1024 * 1024)),
                      db=db, user=user, active="community", county=county, sub=sub, status=422)
    if data:
        photo_name = store_photo(st.settings.upload_dir, data, st.settings.max_upload_bytes)
    assert place is not None
    ob = Observation(place_id=place.id, kind=kind, text=text, photo_path=photo_name, status="unverified", reporter_id=user.id if user else None,
                     created_at=st.clock.now())
    db.add(ob)
    db.flush()
    audit(db, st.clock, user.email if user else "anonymous", "observation.submit", f"observation:{ob.id}", f"place={place.id}", client_ip(request))
    request.session["flash"] = "Thank you. Your report is saved as an UNVERIFIED community observation. It is not an official warning and will be reviewed."
    return RedirectResponse(f"/community?county={place.id}", status_code=303)


@router.get("/media/obs/{oid}", include_in_schema=False)
def observation_photo(oid: int, request: Request, db: Session = Depends(get_db), user: User | None = Depends(current_user)):  # type: ignore[no-untyped-def]
    ob = db.get(Observation, oid)
    if ob is None or not ob.photo_path:
        raise HTTPException(404)
    staff = user is not None and user.role in (Role.OPERATOR, Role.ADMIN)
    if ob.status != "reviewed" and not staff:
        raise HTTPException(404)  # unreviewed photos are never public
    path = state(request).settings.upload_dir / ob.photo_path
    if not path.is_file() or path.resolve().parent != state(request).settings.upload_dir.resolve():
        raise HTTPException(404)
    return FileResponse(path, media_type="image/jpeg", headers={"Cache-Control": "private, max-age=300", "Content-Disposition": "inline"})


@router.get("/start", include_in_schema=False)
def start_page(request: Request, db: Session = Depends(get_db), user: User | None = Depends(current_user)):  # type: ignore[no-untyped-def]
    county, sub = _place(request, db)
    return render(request, "start.html", dict(sectors=SECTORS), db=db, user=user, active="", county=county, sub=sub)


@router.post("/start", include_in_schema=False)
async def start_submit(request: Request, db: Session = Depends(get_db)):  # type: ignore[no-untyped-def]
    form = await read_form(request)
    county, sub = views.resolve_place(db, str(form.get("county", "")) or None, str(form.get("sub", "")) or None)
    sector = str(form.get("sector", "community"))
    sector = sector if sector in dict(SECTORS) else "community"
    resp = RedirectResponse(f"/sector/{sector}?county={county.id}&sub={sub.id if sub else ''}", status_code=303)
    return _remember(resp, county, sub)


@router.get("/more", include_in_schema=False)
def more_page(request: Request, db: Session = Depends(get_db), user: User | None = Depends(current_user)):  # type: ignore[no-untyped-def]
    county, sub = _place(request, db)
    return render(request, "more.html", {}, db=db, user=user, active="more", county=county, sub=sub)


@router.get("/settings", include_in_schema=False)
def settings_page(request: Request, db: Session = Depends(get_db), user: User | None = Depends(current_user)):  # type: ignore[no-untyped-def]
    county, sub = _place(request, db)
    return render(request, "settings.html", {}, db=db, user=user, active="more", county=county, sub=sub)


@router.get("/offline", include_in_schema=False)
def offline_page(request: Request, db: Session = Depends(get_db), user: User | None = Depends(current_user)):  # type: ignore[no-untyped-def]
    return render(request, "offline.html", {}, db=db, user=user, active="")


@router.get("/cap/{rid}", include_in_schema=False)
def original_cap(rid: int, request: Request, db: Session = Depends(get_db), user: User | None = Depends(current_user)):  # type: ignore[no-untyped-def]
    risk = db.get(Risk, rid)
    if risk is None or risk.message is None or risk.message.result != "accepted":
        raise HTTPException(404)
    county, sub = _place(request, db)
    return render(request, "cap.html", dict(risk=risk, voice=Voice), db=db, user=user, active="map", county=county, sub=sub)


@router.get("/search", include_in_schema=False)
def search(request: Request, q: str = "", db: Session = Depends(get_db)):  # type: ignore[no-untyped-def]
    like = f"%{q.strip().lower()[:40]}%"
    hit = db.scalars(select(Place).where(Place.name.ilike(like)).order_by(Place.kind, Place.name)).first() if q.strip() else None
    if hit is None:
        request.session["flash"] = f"No place matched “{q.strip()[:40]}”. Try a county name."
        return RedirectResponse("/map", status_code=303)
    return RedirectResponse(f"/map?county={hit.parent_id or hit.id}&sub={hit.id if hit.parent_id else ''}", status_code=303)
