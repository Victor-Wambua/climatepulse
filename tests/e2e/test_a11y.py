"""axe-core over every reachable screen for every role, at 375 and 1280 px, light and dark. Fails on any serious or critical violation."""

from __future__ import annotations

import json
import os
from collections import Counter

import pytest

from e2e.axe_helpers import axe_scan, login

pytestmark = pytest.mark.e2e

PUBLIC = ["/map?county=kisumu", "/map?county=garissa&window=168", "/map?county=nairobi&window=168", "/sector/farmer?county=kisumu", "/alerts",
          "/alerts/new?county=kisumu", "/alerts/history?county=garissa", "/history", "/prepare", "/community?county=kisumu", "/community/new?county=kisumu",
          "/sources", "/settings", "/more", "/start", "/offline", "/login", "/register", "/no-such-page"]
USER = ["/account"]
OPS = ["/ops", "/ops/ingest", "/ops/pipeline", "/ops/deliveries", "/ops/moderation", "/ops/audit", "/ops/keys"]
ADMIN_ONLY = ["/ops/sources", "/ops/content", "/ops/users"]
ROLES = {"anonymous": (None, PUBLIC), "user": ("user@demo.invalid", PUBLIC[:2] + USER), "observer": ("observer@demo.invalid", PUBLIC[:2] + USER),
         "operator": ("operator@demo.invalid", OPS), "admin": ("admin@demo.invalid", OPS + ADMIN_ONLY)}
SIZES = {"375": {"width": 375, "height": 812}, "1280": {"width": 1280, "height": 800}}
SCHEMES = ["light", "dark"]


@pytest.mark.parametrize("scheme", SCHEMES)
@pytest.mark.parametrize("size", SIZES)
@pytest.mark.parametrize("role", ROLES)
def test_axe_no_serious_or_critical(server, pw, role, size, scheme):
    email, paths = ROLES[role]
    ctx = pw.new_context(viewport=SIZES[size], color_scheme=scheme)
    page = ctx.new_page()
    if email:
        login(page, server, email)
    found: dict[str, list[dict]] = {}
    scanned = 0
    for path in paths:
        resp = page.goto(server + path)
        assert resp is not None
        if resp.status >= 500:
            pytest.fail(f"{path} returned {resp.status}")
        v = axe_scan(page)
        scanned += 1
        if v:
            found[path] = v
    if role == "anonymous" and size == "375" and scheme == "light":  # the CAP source view needs an id from the page
        page.goto(server + "/map?county=garissa&window=168")
        href = page.locator("a:has-text('View original CAP message')").first.get_attribute("href")
        page.goto(server + href)
        v = axe_scan(page)
        if v:
            found[href] = v
    out = os.environ.get("CP_AXE_OUT")
    if out:
        with open(out, "a") as f:
            f.write(json.dumps({"role": role, "size": size, "scheme": scheme, "scanned": scanned, "violations": found}) + "\n")
    bad = {p: [x for x in vs if x["impact"] in ("serious", "critical")] for p, vs in found.items()}
    bad = {p: vs for p, vs in bad.items() if vs}
    counts = Counter(x["id"] for vs in bad.values() for x in vs)
    assert not bad, f"{role}/{size}/{scheme}: {dict(counts)} {json.dumps(bad)[:1500]}"
