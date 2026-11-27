import json

import pytest

from climatepulse.config import Settings
from climatepulse.fetcher import (
    HttpResponse,
    LiveFetchRefused,
    check_guards,
    fetch_cap,
    fetch_forecast,
    robots_allows,
)
from climatepulse.models import Place, Source
from climatepulse.seed import make_forecast_json

LIVE = Settings(live_fetch=True, openmeteo_noncommercial_ack=True)
RSS = b'<rss><channel><title>t</title><item><title>a</title><link>https://example.invalid/a.xml</link><guid>1</guid></item></channel></rss>'


class Fake:
    def __init__(self, routes, robots=b"User-agent: *\nAllow: /"):
        self.routes, self.robots, self.calls = routes, robots, []

    def get(self, url, headers, timeout=15.0):
        self.calls.append(url)
        if url.endswith("/robots.txt"):
            return HttpResponse(200, {}, self.robots)
        for k, v in self.routes.items():
            if url.startswith(k):
                return HttpResponse(200, {"etag": "abc"}, v)
        return HttpResponse(404, {}, b"")


def enable(src):
    src.enabled, src.live_fetch_enabled = True, True


def test_default_off_everywhere(base, clock):
    with pytest.raises(LiveFetchRefused, match="off"):
        check_guards(base.get(Source, "kmd-cap"), Settings(), clock, ack_terms=True)
    for sid in ("kmd-cap", "open-meteo", "chirps"):
        s = base.get(Source, sid)
        assert not s.enabled and not s.live_fetch_enabled


def test_refuses_when_source_off_synthetic_or_terms_unacknowledged(base, clock):
    kmd = base.get(Source, "kmd-cap")
    with pytest.raises(LiveFetchRefused, match="not enabled"):
        check_guards(kmd, LIVE, clock, ack_terms=True)
    enable(kmd)
    with pytest.raises(LiveFetchRefused, match="UNCONFIRMED"):
        check_guards(kmd, LIVE, clock, ack_terms=False)
    check_guards(kmd, LIVE, clock, ack_terms=True)
    syn = base.get(Source, "synthetic-cap")
    enable(syn)
    with pytest.raises(LiveFetchRefused, match="Synthetic"):
        check_guards(syn, LIVE, clock, ack_terms=True)
    om = base.get(Source, "open-meteo")
    enable(om)
    with pytest.raises(LiveFetchRefused, match="NON-COMMERCIAL"):
        check_guards(om, Settings(live_fetch=True), clock, ack_terms=True)


def test_rate_limit(base, clock):
    kmd = base.get(Source, "kmd-cap")
    enable(kmd)
    kmd.last_attempt_at = clock.now()
    with pytest.raises(LiveFetchRefused, match="Rate limit"):
        check_guards(kmd, LIVE, clock, ack_terms=True)
    clock.advance(seconds=601)
    check_guards(kmd, LIVE, clock, ack_terms=True)


def test_robots_disallow_blocks_fetch(base, clock):
    kmd = base.get(Source, "kmd-cap")
    enable(kmd)
    http = Fake({}, robots=b"User-agent: *\nDisallow: /")
    assert not robots_allows("https://meteo.go.ke/api/cap/rss.xml", http)
    with pytest.raises(LiveFetchRefused, match="robots"):
        fetch_cap(base, kmd, clock, LIVE, http, ack_terms=True, sleep=lambda s: None)
    assert not any(c.endswith("rss.xml") for c in http.calls)


def test_fetch_cap_with_fake_http_rejects_unlisted_sender(base, clock):
    kmd = base.get(Source, "kmd-cap")
    enable(kmd)
    from climatepulse.seed import cap_fixture_text

    xml = cap_fixture_text("rain_west", clock.now()).encode()
    http = Fake({"https://meteo.go.ke/api/cap/rss.xml": RSS, "https://example.invalid/a.xml": xml})
    kmd.url = "https://meteo.go.ke/api/cap/rss.xml"
    res = fetch_cap(base, kmd, clock, LIVE, http, ack_terms=True, sleep=lambda s: None)
    assert len(res) == 1 and not res[0].accepted and "sender_not_allowed" in res[0].reasons  # empty allow-list by default
    assert kmd.etag == "abc" and kmd.last_success_at == clock.now()


def test_fetch_forecast_with_fake_http(base, clock):
    om = base.get(Source, "open-meteo")
    enable(om)
    body = json.dumps(make_forecast_json(-1.29, 36.82, clock.now(), "wet", 2)).encode()
    http = Fake({"https://api.open-meteo.com/v1/forecast": body})
    assert fetch_forecast(base, om, base.get(Place, "nairobi"), clock, LIVE, http, ack_terms=True) == 1
    assert om.last_success_at == clock.now()
    assert "timezone=Africa%2FNairobi" in [c for c in http.calls if "forecast" in c][0]


def test_real_network_is_blocked_in_tests():
    from climatepulse.fetcher import HttpClient

    with pytest.raises(Exception):
        HttpClient().get("https://example.com/", {})
