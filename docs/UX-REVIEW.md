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
| Low | Community report, mobile | Header (search plus two selects) uses about 210 px above the form | Not changed (shared header) | Open |
| Low | Moderation | Reject has no confirmation step | Behaviour change, out of scope | Open |
| Low | Settings | Some inline links remain under 44 px high | Not changed | Open |

## Not reviewed or not fixed
Real screen-reader testing; Kiswahili; the tile map (not built); contrast was assessed visually plus the project's existing `tools/contrast.mjs` token check, not re-run per page; print styles for reports. The static prototype in `design/prototype/` was not changed; it does not have the mobile summary card (drift noted).

## Verification
160 tests pass (coverage 90.6 %), 5 e2e pass, ruff, mypy, bandit clean, pip-audit no known vulnerabilities.

Screenshots: `docs/screenshots/ux-review/`.
