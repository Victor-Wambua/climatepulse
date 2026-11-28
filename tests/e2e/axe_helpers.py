"""Shared helpers for the accessibility and keyboard e2e tests (axe-core is vendored, dev-only, never served by the app)."""

from __future__ import annotations

import re
from pathlib import Path

from climatepulse.crypto import totp_now
from e2e.conftest import PW, clock_now

AXE = (Path(__file__).parent / "vendor" / "axe.min.js").read_text()
TAGS = ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa", "best-practice"]
_SECRETS: dict[str, str] = {}


def login(page, base: str, email: str) -> None:
    """Sign in through the real forms. Privileged roles enrol/verify TOTP using the server's test clock."""
    page.goto(base + "/login")
    page.fill("#l-e", email)
    page.fill("#l-p", PW)
    page.click("button:has-text('Continue')")
    if "/login/mfa" in page.url:
        secret = _SECRETS.get(email)
        if page.locator("p.mono.pre").count():
            secret = page.locator("p.mono.pre").first.inner_text().strip()
            _SECRETS[email] = secret
        assert secret, "no TOTP secret known for " + email
        page.fill("#m-c", totp_now(secret, at=clock_now(base)))
        page.click("button:has-text('Verify')")
        page.wait_for_url(re.compile("/ops"))


def axe_scan(page) -> list[dict]:
    """Run axe-core on the current page; returns the violations (impact, id, nodes)."""
    page.evaluate(AXE)
    res = page.evaluate("tags => axe.run(document, {runOnly: {type: 'tag', values: tags}})", TAGS)
    return [{"id": v["id"], "impact": v["impact"], "help": v["help"], "nodes": [n["target"] for n in v["nodes"]][:5], "count": len(v["nodes"])}
            for v in res["violations"]]
