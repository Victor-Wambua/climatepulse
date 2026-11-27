# ClimatePulse — clickable prototype (Phase A)

**Simulated — design prototype. All data is synthetic demonstration data. No real alerts, SMS or email are sent; no network calls are made.** Self-contained vanilla HTML/CSS/JS (no CDN, no web fonts, no build step).

## Open it
```
cd climatepulse/tools && npm i            # first time only (Playwright, for verification scripts)
node serve.mjs ../design 4380             # static server, port 4380
open http://localhost:4380/prototype/     # prototype
open http://localhost:4380/hifi/          # hi-fi gallery, tokens, component specimen
open http://localhost:4380/wireframes/    # wireframes
```
Opening `design/prototype/index.html` directly from disk also works (no fetches).

## What to try
1. **Map:** click markers; change **time window** and **hazard layer**; search "Nyando" (arrow keys + Enter); pick Garissa then subcounty Fafi to see a **data-gap** note; **Lite mode** and **Hide map**.
2. **Scenario menu (top bar):** Stale data · Provider down · Offline · All clear · Loading. Watch cards, markers and banners change.
3. **View original CAP** on an official card (synthetic example message).
4. **Sectors:** Farmer / School / Business / Community; change location.
5. **Alerts:** subscription list; **New** (try empty submit, bad email, `0712` phone, missing consent); **History and delivery** (Failed, Bounced, Held, Queued, Sent) and **Details → Retry**; remove a subscription.
6. **History:** switch place and comparison; the checksum is identical for identical parameters; Copy query / Export (simulated).
7. **Community:** read observations; **Report** one (try a phone number, short text, then valid); try markup as text (escaped).
8. **Operator:** `#/ops` → email any valid address, password 12+ characters, code `123456`; Source health, Alert pipeline (5 messages, 1 accepted / 4 rejected), Moderation (approve/reject), Audit log, Sign out.
9. **Settings:** Kiswahili (draft), dark theme, Lite mode, Delete my data (type DELETE). **Setup guide** `#/start`. **State gallery** `#/states`.

## Simulated vs real
Everything: the clock is fixed at **27 Nov 2026 09:00 EAT** so stale and expiry logic is deterministic; "fetched" times are fixtures; SMS is a sandbox label; MFA code is fixed; locate-once picks Kisumu East; CSV export and quiet-hours save are toasts only; observations persist only in memory (reload resets). Fixtures include **synthetic CAP examples** (identifier `SYNTHETIC-EXAMPLE-000n`, sender `example-issuer@climatepulse.invalid`) modelled on the structure of the CAP 1.2 message read from the KMD feed; they are not real warnings and the issuer string is shown as a synthetic example.

## Verification (executed)
| Check | Result |
|---|---|
| Playwright click-through (`tools/clickthrough.mjs`), headless Chromium, 4 viewports (1440 desktop, 820 tablet, 390 and 320 phones) | **526 / 526 checks passed**, **0 console or page errors** |
| Contrast (`tools/contrast.mjs`) | 108 token pairs (light + dark): 0 failures; 11,920 rendered text samples across 28 route/state variants × light/dark × desktop/phone: 0 below threshold |
| Screenshots (`tools/shots.mjs`) | 62 PNGs in `design/screenshots/`, viewed and issues fixed during the session |
Defects found and fixed by verification: absolutely positioned screen-reader text inside tables widened the whole page on phones; the selects row overflowed at 320 px; polygon tags overlapped markers; the in-progress chart label collided with the bar; skip link was not the first focus stop after load; operator sign-in did not re-render when the hash did not change.
Raw results: `screenshots/clickthrough-results.json`, `screenshots/contrast-results.json`.

What the click-through asserts includes the product-critical rules: every guidance card (across all 20 places and 4 windows) carries "not an official warning" with a hollow glyph; every official card has the official band and a filled glyph; forecast guidance never raises the highest-official-warning banner; stale/provider-down/offline/all-clear/loading states render; validation errors, delivery statuses, reproducible checksum, XSS escaping, MFA, moderation and audit.

## Files
`prototype/index.html` (shell + icon sprite) · `styles.css` · `tokens.css` (generated) · `data.js` (synthetic fixtures) · `app.js` (router, views, logic). About 44 KB gzipped in total.
