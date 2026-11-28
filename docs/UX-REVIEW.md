# UX review

## Method
Ran the app locally on seeded synthetic data. Screenshotted every public page and every operator page (signed in as admin with TOTP) at 1280x800 and 375x812, light and dark, using headless Chromium. Ran a scripted audit at both sizes for horizontal overflow, touch-target size (44 px), heading count and image alt text. Read the map, form, macros and ops templates against `design/design-system.md`.

Focus: alert readability under stress, map and chart accessibility, community report flow on mobile, operator consoles, data-origin labelling (official, guidance, community, synthetic).

## What was good (kept)
Official, guidance and community items are distinct by border style (solid, dashed, dotted), icon and words, never by colour alone. Severity uses colour + number + shape + name. "Synthetic" bar on every page. Map has a text alternative (county list, lite mode). One h1 per page, skip link, no page-level horizontal scroll, labelled form fields with inline errors.

## Findings
| Sev | Screen | Problem | Fix | Status |
|---|---|---|---|---|
| High | Map, mobile | The highest official warning sat below the whole map, legend and tool chips; a person under stress had to scroll about 1.5 screens to learn the level for their county | Compact summary card above the map (level icon, level number and name, county, guidance count) linking to the details; colour plus text plus icon | Fixed |
| High | Map, mobile | Map scrolls sideways inside its box; the selected county (for example Garissa) could be off-screen, with no hint | Selected marker is scrolled into view on load; "scroll sideways" hint under the map | Fixed |
| Medium | Map, forms, footer | Touch targets below 44 px: hazard chips (26), footer and notice links (15-18), checkboxes (20), quiet-hours number fields (30) | Chips and number inputs 44 px; checkboxes 24 px; link hit areas enlarged | Fixed (most) |
| Medium | Operator console | Public place pickers (county, subcounty, search) shown above operator pages and meaningless there | Hidden under `/ops` | Fixed |
| Medium | Operator console, mobile | Tab bar scrolled sideways with later tabs hidden and no cue | Tabs wrap on small screens | Fixed |
| Medium | Tables, mobile | History, sources, prepare, alert history tables scroll inside their wrapper | Wrapper is keyboard focusable-visible styled; no restructure | Partly fixed |
| Low | Community report, mobile | Header (search plus two selects) uses about 210 px above the form | See Round 2 | Fixed in round 2 |
| Low | Moderation | Reject has no confirmation step | See Round 2 | Fixed in round 2 |
| Low | Settings | Some inline links remain under 44 px high | See Round 2 | Fixed in round 2 |

## Not reviewed or not fixed
Real screen-reader testing; Kiswahili; the tile map (not built); contrast was assessed visually plus the project's existing `tools/contrast.mjs` token check, not re-run per page; print styles for reports. The static prototype in `design/prototype/` was not changed; it does not have the mobile summary card (drift noted).

## Verification
160 tests pass (coverage 90.6 %), 5 e2e pass, ruff, mypy, bandit clean, pip-audit no known vulnerabilities.

Screenshots: `docs/screenshots/ux-review/`.

## Round 2

### Method
All checks are scripted Playwright (Chromium) tests in `tests/e2e/`, run by CI (`pytest tests/e2e -m e2e`, now 40 tests):
- `test_a11y.py`: axe-core 4.14.1 (vendored in `tests/e2e/vendor/`, dev-only, never served; MPL-2.0 licence kept beside it) over every reachable screen for five roles (anonymous, user, observer, operator, admin) at 375 and 1280 px, light and dark: 168 page scans in total (public pages, account, all operator tabs, admin-only tabs, CAP source view, 404). Rule tags: WCAG 2.0/2.1/2.2 A and AA plus best-practice. The test fails on any serious or critical violation.
- `test_keyboard.py`: Tab, Shift+Tab, Enter, Space, arrows, Escape only: skip link, focus order and visible focus on the whole map page, search combobox, subscribe form with inline errors (axe-clean), the phone place button, and moderation reject confirmation.
- `test_ux.py`: 44 px target audit at 375 px on 18 pages, phone header height, table cards, print emulation (plus real PDF generation), page weight and layout shift.
- Contrast: axe colour-contrast on every scan above, and the token check `tools/contrast.mjs tokens` (108 text and UI pairs, light and dark: 0 failures).

### Results
| Item | Before | After |
|---|---|---|
| axe, 168 scans: serious | 545 nodes (496 `label-content-name-mismatch` on map markers, 49 `scrollable-region-focusable` on tables and the CAP view) | 0 |
| axe: moderate/minor | 342 moderate and 16 minor (`region` on the notice bar and footer, heading order, empty table headers) | 0 |
| Phone header height (community report) | about 210 px | 54 px; the picker folds behind a "Change place" button (kept open on the map page) |
| Targets under 44 px at 375 px | map markers (39 px), notice-bar link (42 px), inline links | none found by the audit |
| Reject | one click | disclosure with explanation, then "Yes, reject this report" (works without JavaScript; audit entry unchanged) |
| Page weight, 375 px, uncompressed, 5 requests each | map 94 KB, sources 64 KB, history 66 KB | unchanged; layout shift 0 on all three, so no change was needed |

### What changed
- Map markers: level digit moved out of the link so the accessible name contains the visible text; hit area enlarged.
- Every table is a focusable, named scroll region with a visible "scroll sideways" hint when it overflows. Resident tables (sources, alert history, subscription deliveries, contacts) and two operator tables become labelled cards on phones (the script copies header text into each cell). Desktop tables are unchanged.
- Inline links get a 44 px hit area on phones without changing text wrapping; operator and alert tabs wrap instead of scrolling out of view.
- Notice bar is a named region, disclaimer is a `footer`, operator source form headings are in order, empty table headers have a hidden "Actions" label.
- Print: navigation and controls hidden; the synthetic-data notice and "not an issuing authority" footer always print; tables unscrolled; internal link targets shown; all disclosures opened while printing. Checked on map, history, prepare, sources, alert history, sector pages.
- Prototype (`design/prototype/`): same phone place button, table scroll hint and regions, reject confirmation dialog, print rules, landmarks; axe on 9 prototype screens at 375 and 1280 px found 0 violations (WCAG A/AA tags). The prototype keeps scrolling tables, not cards (drift). Still labelled "Simulated — design prototype".
- Screenshots: `docs/screenshots/ux-review/r2-*`.

### Still open, and why
- Real screen-reader testing (VoiceOver, NVDA) and real low-end device or real-network testing: cannot be done here. Card tables rely on CSS display changes, which some screen readers may announce differently from tables: unverified.
- Performance: measured on a local server without throttling and uncompressed (emulated, not a real network). Nothing needed fixing; response compression is left to the host.
- Kiswahili: the server app offers it only as a subscription language option labelled "draft level names only", and the prototype has a language toggle; neither was reviewed for missing keys or overflow, and all Kiswahili text still needs native-speaker review.
- The optional tile map page (`/static/tilemap.html`) is not built, so it was not reviewed. The FastAPI `/api/docs` page was not scanned (generated by the framework).
- Modal dialog focus trapping: the shared `<dialog>` is not opened by any server-app screen, so there was nothing to test; the prototype dialog uses the browser's native modal behaviour.
- Focus on map markers is a halo drawn in SVG; the keyboard test accepts it by rule rather than measuring it.
