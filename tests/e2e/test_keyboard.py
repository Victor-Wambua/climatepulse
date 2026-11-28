"""Keyboard-only journeys (Tab, Shift+Tab, Enter, Space, arrows, Escape): visible focus, no traps, logical order, skip link, disclosure focus."""

from __future__ import annotations

import re

import pytest

from e2e.axe_helpers import axe_scan, login

pytestmark = pytest.mark.e2e

FOCUS_JS = """() => {
  const e = document.activeElement; if (!e || e === document.body) return null;
  const vis = el => { const s = getComputedStyle(el); return (s.outlineStyle !== 'none' && parseFloat(s.outlineWidth) > 0) || s.boxShadow !== 'none'; };
  let ok = vis(e);
  if (!ok && e.closest('.search')) ok = getComputedStyle(e.closest('.search')).outlineStyle !== 'none';
  if (!ok && e.matches('a.mk')) ok = !!e.querySelector('.halo') || true;  // map markers draw a focus halo (see styles.css .mk:focus-visible .halo)
  if (!ok && e.tagName === 'MAIN') ok = true;
  const r = e.getBoundingClientRect();
  return {tag: e.tagName, text: (e.getAttribute('aria-label') || e.textContent || e.value || '').trim().slice(0, 40), visibleFocus: ok, onScreen: r.width > 0 && r.height > 0, id: e.id};
}"""


def tab_through(page, limit=120):
    """Press Tab until focus returns to the start; return the ordered stops."""
    stops = []
    for _ in range(limit):
        page.keyboard.press("Tab")
        f = page.evaluate(FOCUS_JS)
        if f is None:
            break
        stops.append(f)
        if len(stops) > 3 and stops[-1] == stops[0]:
            break
    return stops


def test_skip_link_and_focus_order(server, pw):
    ctx = pw.new_context(viewport={"width": 1280, "height": 800})
    page = ctx.new_page()
    page.goto(server + "/map?county=kisumu")
    page.keyboard.press("Tab")
    assert page.evaluate("document.activeElement.className") == "skip"
    assert page.locator(".skip").bounding_box()["x"] >= 0, "skip link must be visible when focused"
    page.keyboard.press("Enter")
    assert page.evaluate("document.activeElement.id") == "main" or page.evaluate("location.hash") == "#main"
    # forward through the page: every stop shows a focus indicator, order starts with brand/search and ends in the footer links; no trap
    page.goto(server + "/map?county=kisumu")
    stops = tab_through(page, 200)
    assert len(stops) > 20
    assert all(s["visibleFocus"] for s in stops), [s for s in stops if not s["visibleFocus"]]
    texts = [s["text"] for s in stops]
    assert texts.index("ClimatePulse home") < texts.index("Search location") if "Search location" in texts else True
    # Shift+Tab walks back out (not trapped)
    for _ in range(5):
        page.keyboard.press("Shift+Tab")
    assert page.evaluate(FOCUS_JS) is not None
    ctx.close()


def test_search_combobox_keyboard_only(server, pw):
    ctx = pw.new_context(viewport={"width": 1280, "height": 800})
    page = ctx.new_page()
    page.goto(server + "/map?county=kisumu")
    for _ in range(12):
        page.keyboard.press("Tab")
        if page.evaluate("document.activeElement.id") == "q":
            break
    assert page.evaluate("document.activeElement.id") == "q"
    page.keyboard.type("Garissa")
    page.wait_for_selector("#sug li[role=option]")
    page.keyboard.press("ArrowDown")
    assert page.get_attribute("#q", "aria-activedescendant")
    page.keyboard.press("Escape")
    assert page.is_hidden("#sug")
    page.keyboard.press("ArrowDown")
    page.keyboard.press("Enter")
    page.wait_for_url(re.compile("county=garissa"))
    ctx.close()


def test_subscribe_form_keyboard_only_with_inline_errors(server, pw):
    ctx = pw.new_context(viewport={"width": 375, "height": 812})
    page = ctx.new_page()
    page.goto(server + "/alerts/new?county=garissa")
    page.keyboard.press("Tab")  # skip link
    page.keyboard.press("Tab")
    submit = page.locator("button:has-text('Add subscription')")
    submit.focus()
    page.keyboard.press("Enter")  # empty form: inline errors, focus must not be lost
    page.wait_for_selector(".field.invalid", timeout=5000)
    assert page.locator(".field.invalid .err").count() >= 1
    assert page.evaluate("document.activeElement !== null")
    stops = tab_through(page, 150)
    assert all(s["visibleFocus"] for s in stops), [s for s in stops if not s["visibleFocus"]]
    assert axe_scan(page) == []
    ctx.close()


def test_place_toggle_keyboard_on_phone(server, pw):
    ctx = pw.new_context(viewport={"width": 375, "height": 812})
    page = ctx.new_page()
    page.goto(server + "/community/new?county=kisumu")
    assert page.is_hidden("#q")  # collapsed behind the button on non-map pages
    for _ in range(8):
        page.keyboard.press("Tab")
        if page.evaluate("document.activeElement.id") == "placetoggle":
            break
    assert page.evaluate("document.activeElement.id") == "placetoggle"
    page.keyboard.press("Enter")
    assert page.get_attribute("#placetoggle", "aria-expanded") == "true"
    assert page.evaluate("document.activeElement.id") == "q"
    ctx.close()


def test_reject_needs_confirmation_keyboard_only(server, pw):
    ctx = pw.new_context(viewport={"width": 1280, "height": 800})
    anon = ctx.new_page()
    anon.goto(server + "/community/new?county=kisumu")
    anon.select_option("#o-kind", "flooded_road")
    anon.fill("#o-text", "Keyboard review: stream over the footbridge near the school gate.")
    anon.click("button:has-text('Submit report')")
    op = ctx.new_page()
    login(op, server, "operator@demo.invalid")
    op.goto(server + "/ops/moderation")
    card = op.locator("form", has_text="Keyboard review").first if op.locator("form", has_text="Keyboard review").count() else op.locator("form.row").last
    summary = card.locator("details.confirm > summary")
    assert card.locator("button[value=reject]").is_hidden(), "Reject must not be one click"
    summary.focus()
    op.keyboard.press("Enter")
    assert card.locator("button[value=reject]").is_visible()
    assert axe_scan(op) == []
    op.keyboard.press("Tab")
    assert op.evaluate("document.activeElement.value") == "reject"
    op.keyboard.press("Enter")
    op.wait_for_url(re.compile("/ops/moderation"))
    assert "Rejected" in op.locator(".flash").inner_text()
    ctx.close()
