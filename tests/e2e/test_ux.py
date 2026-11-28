"""Round 2 UX checks: phone header, touch targets, table cards, print, page weight and layout shift."""

from __future__ import annotations

import contextlib

import pytest

pytestmark = pytest.mark.e2e

PHONE_PAGES = ["/map?county=kisumu", "/map?county=garissa&window=168", "/sector/farmer?county=kisumu", "/sector/business?county=kisumu", "/alerts", "/alerts/new?county=kisumu",
               "/alerts/history?county=garissa&all=1", "/history", "/prepare", "/community?county=kisumu", "/community/new?county=kisumu", "/sources", "/settings",
               "/more", "/start", "/login", "/register", "/offline"]

SMALL_TARGETS = """() => [...document.querySelectorAll('a[href],button,select,input:not([type=hidden]),textarea,summary')].filter(e => {
  const r = e.getBoundingClientRect(), s = getComputedStyle(e);
  if (!(r.width > 0 && r.height > 0) || s.visibility === 'hidden' || e.classList.contains('skip')) return false;
  if (e.type === 'checkbox' || e.type === 'radio') { const l = e.closest('label'); if (l) return l.getBoundingClientRect().height < 44; }
  const a = getComputedStyle(e, '::after');
  if (a.position === 'absolute' && parseFloat(a.height) >= 44) return false;
  return r.height < 44;
}).map(e => e.tagName + ' ' + (e.textContent || e.value || '').trim().slice(0, 40))"""


def test_phone_touch_targets_at_least_44px(server, pw):
    ctx = pw.new_context(viewport={"width": 375, "height": 812})
    page = ctx.new_page()
    for path in PHONE_PAGES:
        page.goto(server + path)
        assert page.evaluate(SMALL_TARGETS) == [], path
    ctx.close()


def test_report_form_reachable_sooner_on_phone(server, pw):
    ctx = pw.new_context(viewport={"width": 375, "height": 812})
    page = ctx.new_page()
    page.goto(server + "/community/new?county=kisumu")
    header_bottom = page.evaluate("document.querySelector('header.top').getBoundingClientRect().bottom")
    assert header_bottom < 170, header_bottom  # was about 210 before the pickers folded away
    assert page.is_visible("#o-text") and page.locator("#o-text").bounding_box()["y"] < 700
    page.click("#placetoggle")
    assert page.is_visible("#q") and page.is_visible("#cty")
    page.goto(server + "/map?county=kisumu")
    assert page.is_visible("#cty"), "the map page keeps the pickers open"
    ctx.close()


def test_tables_are_cards_or_labelled_scroll_regions(server, pw):
    ctx = pw.new_context(viewport={"width": 375, "height": 812})
    page = ctx.new_page()
    page.goto(server + "/sources")
    assert page.locator("table.stacked").count() == 1
    assert page.evaluate("getComputedStyle(document.querySelector('table.stacked tr:nth-child(1) td')).display") == "block"
    assert page.evaluate("document.documentElement.scrollWidth <= document.documentElement.clientWidth")
    page.goto(server + "/map?county=kisumu")
    page.locator("details.panelbox summary").click()
    for w in page.locator(".tablewrap").all():
        assert w.get_attribute("role") == "region" and w.get_attribute("aria-label") and w.get_attribute("tabindex") == "0"
    ctx.close()
    ctx = pw.new_context(viewport={"width": 1280, "height": 800})
    page = ctx.new_page()
    page.goto(server + "/sources")
    assert page.evaluate("getComputedStyle(document.querySelector('table.stacked td')).display") == "table-cell"  # desktop keeps real tables
    ctx.close()


@pytest.mark.parametrize("path", ["/map?county=garissa&window=168", "/history", "/prepare", "/sources", "/alerts/history?county=garissa&all=1", "/sector/business?county=kisumu"])
def test_print_styles_keep_notices_and_drop_chrome(server, pw, path):
    ctx = pw.new_context(viewport={"width": 1280, "height": 800})
    page = ctx.new_page()
    page.goto(server + path)
    page.emulate_media(media="print")
    shown = lambda sel: page.evaluate(f"(() => {{ const e = document.querySelector('{sel}'); return !!e && getComputedStyle(e).display !== 'none'; }})()")  # noqa: E731
    assert shown(".protobar") and shown(".disclaimer"), "synthetic-data and not-an-authority notices must print"
    assert not shown("header.top") and not shown("nav.tabbar") and not shown("nav.rail")
    assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth + 1")
    pdf = page.pdf(format="A4")
    assert pdf.startswith(b"%PDF")
    ctx.close()


def test_page_weight_requests_and_layout_shift(server, pw):
    """Emulated measurement (local server, no throttling) on the three heaviest pages."""
    ctx = pw.new_context(viewport={"width": 375, "height": 812})
    for path in ["/map?county=garissa&window=168", "/sources", "/history"]:
        page = ctx.new_page()
        sizes: list[int] = []
        def count(r, sizes=sizes):
            with contextlib.suppress(Exception):  # a response can be discarded mid-navigation
                sizes.append(len(r.body()))

        page.on("response", count)
        page.add_init_script("window.__cls = 0; new PerformanceObserver(l => { for (const e of l.getEntries()) if (!e.hadRecentInput) window.__cls += e.value; }).observe({type: 'layout-shift', buffered: true});")
        page.goto(server + path, wait_until="networkidle")
        page.wait_for_timeout(300)
        cls = page.evaluate("window.__cls")
        assert cls < 0.1, (path, cls)
        assert sum(sizes) < 400_000, (path, sum(sizes))
        assert len(sizes) < 15, (path, len(sizes))
        page.close()
    ctx.close()
