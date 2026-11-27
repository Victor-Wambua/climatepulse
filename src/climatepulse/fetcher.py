"""Explicit live fetching. ONLY reachable from the CLI commands ``fetch-cap`` and ``fetch-forecast``; never from the web app,
never from tests (tests inject a fake HTTP client and block sockets), and OFF by default.

Guards, in order: global switch (CP_LIVE_FETCH=1) -> source enabled + live_fetch_enabled -> terms acknowledgement ->
minimum interval (rate limit) -> robots.txt -> conditional request (ETag) -> polite single-threaded fetch.
"""

from __future__ import annotations

import time
from dataclasses import dataclass
from datetime import timedelta
from urllib.parse import urlencode, urlparse
from urllib.robotparser import RobotFileParser

from sqlalchemy.orm import Session

from .clock import Clock
from .config import Settings
from .domain import TermsStatus
from .ingest import IngestResult, ingest_cap
from .models import Place, Source
from .sources.cap import CapError, parse_rss
from .sources.forecast import ForecastError, derive_guidance, parse_openmeteo, store_forecast

USER_AGENT = "ClimatePulseBot/0.1 (research pilot; contact via CP_CONTACT_EMAIL)"
MAX_ITEMS = 5


class LiveFetchRefused(RuntimeError):
    """Raised BEFORE any network access when a guard says no."""


@dataclass
class HttpResponse:
    status: int
    headers: dict[str, str]
    body: bytes


class HttpClient:
    def get(self, url: str, headers: dict[str, str], timeout: float = 15.0) -> HttpResponse:  # pragma: no cover (real network; never run in tests)
        import httpx

        r = httpx.get(url, headers=headers, timeout=timeout, follow_redirects=False)
        return HttpResponse(r.status_code, {k.lower(): v for k, v in r.headers.items()}, r.content[:2_000_000])


def check_guards(source: Source, settings: Settings, clock: Clock, *, ack_terms: bool) -> None:
    if not settings.live_fetch:
        raise LiveFetchRefused("Live fetching is off. Set CP_LIVE_FETCH=1 deliberately to enable it.")
    if not source.enabled or not source.live_fetch_enabled:
        raise LiveFetchRefused(f"Source {source.id} is not enabled for live fetching (enabled={source.enabled}, live_fetch_enabled={source.live_fetch_enabled}).")
    if source.is_synthetic:
        raise LiveFetchRefused("Synthetic sources have nothing to fetch.")
    if source.terms_status is TermsStatus.NON_COMMERCIAL_ONLY and not settings.openmeteo_noncommercial_ack:
        raise LiveFetchRefused("This provider's free tier is NON-COMMERCIAL ONLY. Set CP_OPENMETEO_NONCOMMERCIAL_ACK=1 to confirm a non-commercial pilot.")
    if source.terms_status is TermsStatus.UNCONFIRMED and not ack_terms:
        raise LiveFetchRefused("Terms are UNCONFIRMED. Pass --ack-unconfirmed-terms to fetch for internal evaluation only; do not publish.")
    now = clock.now()
    if source.last_attempt_at and now - source.last_attempt_at < timedelta(seconds=source.min_fetch_interval_s):
        raise LiveFetchRefused(f"Rate limit: wait {source.min_fetch_interval_s}s between fetches of {source.id}.")


def robots_allows(url: str, http: HttpClient) -> bool:
    p = urlparse(url)
    robots_url = f"{p.scheme}://{p.netloc}/robots.txt"
    rp = RobotFileParser()
    try:
        resp = http.get(robots_url, {"User-Agent": USER_AGENT})
    except Exception:  # noqa: BLE001 - network failure: be conservative and refuse
        return False
    if resp.status in (401, 403):
        return False
    if resp.status >= 400:
        return True  # no robots.txt => no restrictions declared
    rp.parse(resp.body.decode("utf-8", errors="replace").splitlines())
    return rp.can_fetch(USER_AGENT, url)


def _get(source: Source, url: str, http: HttpClient, clock: Clock, s: Session, *, conditional: bool = False) -> HttpResponse:
    if not robots_allows(url, http):
        source.last_attempt_at = clock.now()
        source.last_error = "robots.txt disallows or could not be read"
        raise LiveFetchRefused("robots.txt disallows this URL (or could not be read).")
    headers = {"User-Agent": USER_AGENT, "Accept": "*/*"}
    if conditional and source.etag:
        headers["If-None-Match"] = source.etag
    source.last_attempt_at = clock.now()
    resp = http.get(url, headers)
    if conditional and resp.headers.get("etag"):
        source.etag = resp.headers["etag"][:200]
    return resp


def fetch_cap(s: Session, source: Source, clock: Clock, settings: Settings, http: HttpClient | None = None, *, ack_terms: bool = False,
              sleep=time.sleep) -> list[IngestResult]:  # type: ignore[no-untyped-def]
    check_guards(source, settings, clock, ack_terms=ack_terms)
    http = http or HttpClient()
    resp = _get(source, source.url, http, clock, s, conditional=True)
    if resp.status == 304:
        source.last_success_at = clock.now()
        return []
    if resp.status != 200:
        source.last_error = f"HTTP {resp.status}"
        return []
    try:
        meta, items = parse_rss(resp.body)
    except CapError as exc:
        source.last_error = f"feed unreadable: {exc.code}"
        return []
    results: list[IngestResult] = []
    for it in items[:MAX_ITEMS]:
        if not it.link.startswith("https://"):
            continue
        sleep(1.0)
        r = _get(source, it.link, http, clock, s)
        if r.status == 200:
            results.append(ingest_cap(s, source, r.body, clock, max_bytes=settings.max_cap_bytes))
    source.last_success_at = clock.now()
    source.last_error = ""
    return results


def fetch_forecast(s: Session, source: Source, place: Place, clock: Clock, settings: Settings, http: HttpClient | None = None, *, ack_terms: bool = False) -> int:
    check_guards(source, settings, clock, ack_terms=ack_terms)
    http = http or HttpClient()
    q = urlencode({"latitude": place.lat, "longitude": place.lon, "timezone": "Africa/Nairobi", "forecast_days": 7,
                   "current": "temperature_2m,relative_humidity_2m,precipitation,wind_speed_10m,wind_gusts_10m",
                   "daily": "temperature_2m_max,temperature_2m_min,precipitation_sum,wind_gusts_10m_max,precipitation_probability_max"})
    resp = _get(source, f"{source.url}?{q}", http, clock, s)
    if resp.status != 200:
        source.last_error = f"HTTP {resp.status}"
        return 0
    try:
        pf = parse_openmeteo(resp.body)
    except ForecastError as exc:
        source.last_error = str(exc)[:290]
        return 0
    snap = store_forecast(s, source, place, pf, clock.now())
    derive_guidance(s, source, place, snap, clock.now())
    return 1
