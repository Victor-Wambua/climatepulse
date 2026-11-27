"""Jinja2 environment, shared context and helpers. Autoescape is ON for every template (XSS defence)."""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any

from fastapi import Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..clock import EAT, ago, fmt_eat
from ..domain import ALERT_CLASS_LABEL, HAZARD_ICON, HAZARD_LABEL, LEVEL_NAME, LEVEL_NAME_SW_DRAFT
from ..models import Place, User
from .deps import csrf_token, state
from .mapsvg import LABELS, LAKE, OUTLINE, PX, PY, SEA, ellipse_for, poly_pts, pts

TEMPLATE_DIR = Path(__file__).resolve().parent.parent / "templates"
templates = Jinja2Templates(directory=str(TEMPLATE_DIR))
env = templates.env
env.autoescape = True
env.globals.update(
    LEVEL_NAME=LEVEL_NAME, LEVEL_SW=LEVEL_NAME_SW_DRAFT, HAZARD_LABEL=HAZARD_LABEL, HAZARD_ICON=HAZARD_ICON, ALERT_CLASS_LABEL=ALERT_CLASS_LABEL,
    PX=PX, PY=PY, pts=pts, poly_pts=poly_pts, ellipse_for=ellipse_for, LABELS=LABELS, OUTLINE=OUTLINE, LAKE=LAKE, SEA=SEA,
)
env.filters["eat"] = fmt_eat
env.filters["tojson_safe"] = lambda v: json.dumps(v).replace("<", "\\u003c")
env.filters["hhmm"] = lambda d: d.astimezone(EAT).strftime("%H:%M") if d else "—"
env.filters["datetime_eat"] = lambda d: d.astimezone(EAT).strftime("%d %b %H:%M") if d else "—"

from datetime import UTC  # noqa: E402

from jinja2 import pass_context  # noqa: E402


@pass_context
def _ago(ctx, d):  # type: ignore[no-untyped-def]
    return ago(d, ctx.get("now") or datetime.now(UTC))


env.globals["ago"] = _ago

NAV = [("map", "/map", "i-map", "Map"), ("sector", "/sector/farmer", "i-sector", "Sectors"), ("alerts", "/alerts", "i-bell", "Alerts"),
       ("history", "/history", "i-chart", "History"), ("prepare", "/prepare", "i-shield", "Prepare"), ("community", "/community", "i-people", "Community")]
TABBAR = [("map", "/map", "i-map", "Map"), ("sector", "/sector/farmer", "i-sector", "Sectors"), ("alerts", "/alerts", "i-bell", "Alerts"),
          ("prepare", "/prepare", "i-shield", "Prepare"), ("more", "/more", "i-more", "More")]


def counties_json(db: Session) -> str:
    out = []
    for c in db.scalars(select(Place).where(Place.kind == "county").order_by(Place.name)):
        subs = list(db.scalars(select(Place).where(Place.parent_id == c.id).order_by(Place.name)))
        out.append({"id": c.id, "name": c.name, "subs": [{"id": s.id, "name": s.name} for s in subs]})
    return json.dumps(out).replace("<", "\\u003c")


def render(request: Request, name: str, ctx: dict[str, Any] | None = None, *, db: Session, user: User | None, active: str = "",
           county: Place | None = None, sub: Place | None = None, status: int = 200, wide: bool = False) -> HTMLResponse:
    st = state(request)
    now: datetime = st.clock.now()
    counties = list(db.scalars(select(Place).where(Place.kind == "county").order_by(Place.name)))
    subs = list(db.scalars(select(Place).where(Place.parent_id == county.id).order_by(Place.name))) if county else []
    base = {
        "request": request, "user": user, "csrf": csrf_token(request), "now": now, "active": active, "nav": NAV, "tabbar": TABBAR,
        "counties": counties, "subs": subs, "county": county, "sub": sub, "generated_iso": now.isoformat(), "generated_label": fmt_eat(now),
        "places_json": counties_json(db), "tiles_on": bool(st.settings.tiles_url), "env_name": st.settings.env, "wide": wide,
    }
    from ..models import Source

    base["synthetic_mode"] = bool(db.scalar(select(Source.id).where(Source.is_synthetic.is_(True), Source.enabled.is_(True)).limit(1)))
    base["flash"] = request.session.pop("flash", None)
    base.update(ctx or {})
    resp = templates.TemplateResponse(request, name, base, status_code=status)
    return resp  # type: ignore[no-any-return]
