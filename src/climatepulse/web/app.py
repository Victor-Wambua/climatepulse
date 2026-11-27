"""Application factory."""

from __future__ import annotations

import secrets
from collections.abc import Callable
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, PlainTextResponse, Response
from fastapi.staticfiles import StaticFiles
from sqlalchemy import text
from sqlalchemy.orm import Session, sessionmaker
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.middleware.sessions import SessionMiddleware

from .. import __version__
from ..clock import Clock, FakeClock
from ..config import Settings, get_settings
from ..crypto import FieldCipher, derive_field_key
from ..db import Base, make_engine, make_session_factory
from ..models import set_cipher
from .deps import AppState, RateLimiter

STATIC_DIR = Path(__file__).resolve().parent.parent / "static"

CSP = ("default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; connect-src 'self'; "
       "font-src 'self'; object-src 'none'; base-uri 'self'; form-action 'self'; frame-ancestors 'none'; worker-src 'self'")


def create_app(settings: Settings | None = None, clock: Clock | None = None, session_factory: sessionmaker[Session] | None = None,
               create_tables: bool = False) -> FastAPI:
    settings = settings or get_settings()
    clock = clock or Clock()
    set_cipher(FieldCipher(derive_field_key(settings.secret_key, settings.field_key)))
    if settings.env == "staging" and settings.secret_key.startswith("dev-only"):
        raise RuntimeError("Refusing to start in staging with the default CP_SECRET_KEY")
    if session_factory is None:
        engine = make_engine(settings.database_url)
        if create_tables:
            Base.metadata.create_all(engine)
        session_factory = make_session_factory(engine)
    app = FastAPI(title="ClimatePulse", version=__version__, docs_url="/api/docs", redoc_url=None, openapi_url="/api/openapi.json",
                  description="Notification & read API. Official warnings come only from validated CAP inputs; forecast guidance is never official.")
    app.state.cp = AppState(settings=settings, clock=clock, session_factory=session_factory, limiter=RateLimiter(clock))
    app.add_middleware(SessionMiddleware, secret_key=settings.secret_key, same_site="lax", https_only=settings.cookie_secure, max_age=None,
                       session_cookie="cp_session")

    @app.middleware("http")
    async def security_headers(request: Request, call_next: Callable):  # type: ignore[no-untyped-def,type-arg]
        resp: Response = await call_next(request)
        resp.headers.setdefault("Content-Security-Policy", CSP)
        resp.headers.setdefault("X-Content-Type-Options", "nosniff")
        resp.headers.setdefault("Referrer-Policy", "same-origin")
        resp.headers.setdefault("X-Frame-Options", "DENY")
        resp.headers.setdefault("Permissions-Policy", "geolocation=(self), camera=(), microphone=()")
        if request.url.path.startswith(("/login", "/ops", "/account", "/alerts/manage", "/api")):
            resp.headers["Cache-Control"] = "no-store"
        if settings.cookie_secure:
            resp.headers.setdefault("Strict-Transport-Security", "max-age=31536000")
        return resp

    app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")

    @app.get("/healthz", include_in_schema=False)
    def healthz() -> dict[str, str]:
        return {"status": "ok", "version": __version__}

    @app.get("/readyz", include_in_schema=False)
    def readyz(request: Request) -> JSONResponse:
        try:
            with session_factory() as s:
                s.execute(text("select 1"))
            return JSONResponse({"status": "ready"})
        except Exception:  # noqa: BLE001
            return JSONResponse({"status": "database unavailable"}, status_code=503)

    @app.get("/sw.js", include_in_schema=False)
    def sw() -> FileResponse:
        return FileResponse(STATIC_DIR / "sw.js", media_type="text/javascript", headers={"Service-Worker-Allowed": "/", "Cache-Control": "no-cache"})

    @app.get("/manifest.webmanifest", include_in_schema=False)
    def manifest() -> FileResponse:
        return FileResponse(STATIC_DIR / "manifest.webmanifest", media_type="application/manifest+json")

    @app.get("/robots.txt", include_in_schema=False)
    def robots() -> PlainTextResponse:
        return PlainTextResponse("User-agent: *\nDisallow: /ops\nDisallow: /account\nDisallow: /alerts/manage\nDisallow: /api\n")

    from . import account, alerts_routes, api, ops, pages

    for mod in (pages, account, alerts_routes, ops, api):
        app.include_router(mod.router)

    if settings.env == "test":
        @app.post("/__test__/clock", include_in_schema=False)
        async def set_clock(request: Request) -> dict[str, str]:
            """Test-only: move the app clock (CP_ENV=test). Used by the Playwright e2e to demonstrate stale detection."""
            body = await request.json()
            c = request.app.state.cp.clock
            if not isinstance(c, FakeClock):
                raise HTTPException(400, "clock is not controllable")
            if "advance_minutes" in body:
                c.advance(minutes=float(body["advance_minutes"]))
            return {"now": c.now().isoformat()}

    @app.exception_handler(StarletteHTTPException)
    async def http_exc(request: Request, exc: StarletteHTTPException):  # type: ignore[no-untyped-def]
        if exc.status_code in (301, 302, 303, 307, 308):
            return Response(status_code=exc.status_code, headers=exc.headers)
        wants_json = request.url.path.startswith("/api") or "application/json" in request.headers.get("accept", "")
        if wants_json:
            return JSONResponse({"detail": exc.detail}, status_code=exc.status_code, headers=exc.headers)
        from .render import render

        st = request.app.state.cp
        with st.session_factory() as db:
            title = {404: "Page not found", 403: "Not allowed", 401: "Sign in required", 429: "Slow down"}.get(exc.status_code, "Something went wrong")
            return render(request, "error.html", {"code": exc.status_code, "title": title, "detail": exc.detail if exc.status_code != 404 else "That page does not exist."},
                          db=db, user=None, status=exc.status_code)

    return app


def new_secret() -> str:
    return secrets.token_urlsafe(48)


__all__ = ["create_app", "HTMLResponse"]
