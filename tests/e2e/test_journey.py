"""Browser journey against a real running server (synthetic data, sandbox mailer)."""

from __future__ import annotations

import re
from pathlib import Path

import pytest
from e2e.conftest import PW, advance, clock_now

from climatepulse.crypto import totp_now

pytestmark = pytest.mark.e2e
SHOTS = Path(__file__).resolve().parents[2] / "docs" / "screenshots"


def operator_login(page, base, secret=None):
    page.goto(base + "/login")
    page.fill("#l-e", "operator@demo.invalid")
    page.fill("#l-p", PW)
    page.click("button:has-text('Continue')")
    page.wait_for_url(re.compile("/login/mfa"))
    if page.locator("p.mono.pre").count():
        secret = page.locator("p.mono.pre").first.inner_text().strip()
    page.fill("#m-c", totp_now(secret, at=clock_now(base)))
    page.click("button:has-text('Verify')")
    page.wait_for_url(re.compile("/ops"))
    return secret


def test_full_journey(server, pw):
    ctx = pw.new_context(viewport={"width": 1440, "height": 900})
    page = ctx.new_page()
    errors: list[str] = []
    page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
    page.on("pageerror", lambda e: errors.append(str(e)))

    # 1 select a location (search combobox) -> official warning vs guidance labelled correctly
    page.goto(server + "/map")
    assert "Synthetic demonstration data" in page.locator(".protobar").inner_text()
    page.fill("#q", "Kisumu")
    page.wait_for_selector("#sug li[role=option]")
    page.keyboard.press("ArrowDown")
    page.keyboard.press("Enter")
    page.wait_for_url(re.compile(r"county=kisumu"))
    assert page.locator("h1").inner_text().startswith("Kisumu")
    off = page.locator("article.card.official")
    assert off.count() >= 1
    assert "official warning" in off.first.locator(".band").inner_text().lower()
    assert page.locator("article.card.official .band").first.evaluate("e => getComputedStyle(e).backgroundColor") != "rgba(0, 0, 0, 0)"
    page.goto(server + "/map?county=nairobi&window=168")
    g = page.locator("article.card.guide")
    assert g.count() >= 1 and page.locator("article.card.official").count() == 0
    assert "not an official warning" in g.first.inner_text().lower()
    assert g.first.evaluate("e => getComputedStyle(e).borderTopStyle") == "dashed"
    assert "No active official warning" in page.locator(".statusbar").inner_text()
    page.screenshot(path=str(SHOTS / "app-map-nairobi-guidance-desktop.png"))
    page.goto(server + "/map?county=garissa&window=168")
    assert page.locator("article.card.official").first.evaluate("e => getComputedStyle(e).borderTopStyle") == "solid"
    page.screenshot(path=str(SHOTS / "app-map-garissa-flood-desktop.png"))

    # 2 subscribe
    page.goto(server + "/alerts/new?county=garissa")
    page.check("input[name=hazards][value=flood]")
    page.check("input[name=channels][value=email]")
    page.fill("#f-email", "resident@ok.invalid")
    page.check("input[name=consent]")
    page.click("button:has-text('Add subscription')")
    page.wait_for_url(re.compile("/alerts/manage/"))
    manage_url = page.url
    assert "ClimatePulse test message" in page.content() and "sandbox" in page.content().lower()

    # 3 operator ingests a new CAP fixture (Update raising the flood to Level 4) -> alert logged + delivered
    op = ctx.new_page()
    secret = operator_login(op, server)
    op.goto(server + "/ops/ingest")
    op.select_option("#i-fx", "flood_tana_update")
    op.click("button:has-text('Run pipeline')")
    assert "Accepted" in op.locator(".banner.ok").first.inner_text()
    assert "official alert(s) generated" in op.content()
    op.goto(server + "/ops/deliveries")
    assert "OFFICIAL WARNING L4" in op.content() and "Sent (sandbox" in op.content()
    op.screenshot(path=str(SHOTS / "app-ops-deliveries-desktop.png"))
    page.goto(manage_url)
    assert "OFFICIAL WARNING L4" in page.content()
    page.goto(server + "/alerts/history?county=garissa")
    assert "Official" in page.content()

    # 4 stale source shows a banner
    advance(server, 90)
    page.goto(server + "/map?county=garissa&window=168")
    assert page.locator("#stale-banner").count() == 1
    assert "last known" in page.locator("article.card.official").first.inner_text()
    page.screenshot(path=str(SHOTS / "app-map-stale-desktop.png"))

    # 5 community observation (anonymous) -> unverified
    page.goto(server + "/community/new?county=kisumu")
    page.select_option("#o-kind", "flooded_road")
    page.fill("#o-text", "Water covering the road at the market junction, vehicles turning back.")
    page.click("button:has-text('Submit report')")
    page.wait_for_url(re.compile("/community"))
    assert "UNVERIFIED" in page.locator(".flash").inner_text()
    assert "Not an official warning" in page.locator("article.card.comm").first.inner_text()

    # 6 moderation (operator signs in again: privileged sessions time out after 30 idle minutes)
    op2 = ctx.new_page()
    operator_login(op2, server, secret)
    op2.goto(server + "/ops/moderation")
    assert "market junction" in op2.content()
    op2.locator("button:has-text('Mark as reviewed')").first.click()
    op2.wait_for_url(re.compile("/ops/moderation"))
    page.goto(server + "/community?county=kisumu")
    assert "Reviewed by a moderator" in page.content()
    assert errors == [], errors
    ctx.close()


def test_service_worker_offline_last_known_state(server, pw):
    ctx = pw.new_context(viewport={"width": 390, "height": 800})
    page = ctx.new_page()
    page.goto(server + "/map?county=kisumu")
    page.evaluate("navigator.serviceWorker.ready.then(() => true)")
    page.wait_for_function("navigator.serviceWorker.controller !== null || true")
    page.reload()
    page.wait_for_function("navigator.serviceWorker.controller !== null", timeout=10000)
    page.goto(server + "/map?county=kisumu")  # cached by the worker while online
    ctx.set_offline(True)
    page.goto(server + "/map?county=kisumu")
    assert page.locator("#offline-banner").is_visible()
    assert "last saved copy" in page.locator("#offline-banner").inner_text()
    assert page.locator("article.card").count() >= 1  # last-known content still readable
    ctx.set_offline(False)
    ctx.close()


@pytest.mark.parametrize("width,name", [(320, "320"), (390, "mobile")])
def test_no_horizontal_scroll_and_mobile_shots(server, pw, width, name):
    ctx = pw.new_context(viewport={"width": width, "height": 800}, device_scale_factor=1)
    page = ctx.new_page()
    for path in ["/map?county=kisumu", "/map?county=garissa&sub=garissa:dadaab", "/sector/school?county=kisumu", "/alerts/new", "/history", "/prepare",
                 "/community/new", "/sources", "/login", "/alerts/history"]:
        page.goto(server + path)
        overflow = page.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")
        assert overflow <= 0, (path, width, overflow)
        small = page.evaluate("""() => [...document.querySelectorAll('a,button,select,input:not([type=hidden]):not([type=checkbox]):not([type=radio]),textarea')].filter(e => {
            const r = e.getBoundingClientRect(); const s = getComputedStyle(e);
            return r.width > 0 && r.height > 0 && s.visibility !== 'hidden' && (r.width < 24 || r.height < 24) && !(e.tagName === 'A' && e.closest('p,li,td,dd,.sec-note,.disclaimer,.crumb,.sub,.protobar'))
        }).map(e => e.outerHTML.slice(0, 80))""")
        assert small == [], (path, width, small)
    page.goto(server + "/map?county=kisumu")
    page.screenshot(path=str(SHOTS / f"app-map-kisumu-{name}.png"))
    page.goto(server + "/alerts/new?county=kisumu")
    page.screenshot(path=str(SHOTS / f"app-alert-new-{name}.png"))
    ctx.close()


def test_dark_theme_screenshot(server, pw):
    ctx = pw.new_context(viewport={"width": 1440, "height": 900}, color_scheme="dark")
    page = ctx.new_page()
    page.goto(server + "/map?county=kisumu&window=168")
    page.screenshot(path=str(SHOTS / "app-map-kisumu-desktop-dark.png"))
    ctx.close()
