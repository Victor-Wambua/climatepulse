# Design fidelity: built application vs approved design

Method: Playwright (Chromium) screenshots of the **real running app** (`tests/e2e`, files in `docs/screenshots/app-*.png`) compared by eye with the design-package screenshots in `design/screenshots/` and `screen-specifications.md`. No automated pixel diff was run. The app reuses the design's `tokens.css` and `styles.css` unchanged (copied to `static/css/`) plus `app.css` for server-rendered additions.

| Item | Design | Built | Verdict |
|---|---|---|---|
| Map-led layout, left rail (>=900 px), bottom tab bar (<900 px) | yes | yes (same CSS) | Matches |
| Header: brand, search combobox, locate, county + subcounty selects, theme | yes | yes; locate hidden until JS; no EN/SW button | Partial (no language switch) |
| Three provenance voices (solid filled seal band / dashed hollow / dotted) | yes | yes; asserted in e2e via computed border styles | Matches |
| Level glyph = shape + digit + word + hatch; never colour alone | yes | same sprite and patterns | Matches |
| Risk card fields (source, published, valid, coverage, confidence, data class, what it means, what to do, CAP link, alert me, copy) | all | all + attribution + library precautions with draft/reviewed tags | Matches (+) |
| Official polygons hatched with "OFFICIAL · Ln" tags; guidance ellipses dashed | yes | yes; guidance ellipses are smaller/less informative (derived from county points, not model grid) | Partial |
| Stale: bar, hatched card, "last known" chip, marker badge, banner | yes | yes (`docs/screenshots/app-map-stale-desktop.png`) | Matches |
| Time window / layer chips / Lite mode | buttons with JS state | links (server-rendered), same look; chips underlined until `app.css` fix; no "Hide map" separate from Lite | Partial |
| Prototype scenario bar (Stale/Down/Offline) | prototype only | replaced by the real thing (stale detection, SW offline banner); "provider down" banner shown when last attempt errored | Matches intent |
| Sector views | 4 | 4; farmer planting guidance absent (no approved source); business "add a site" absent | Partial |
| Alerts: form, history, details dialog | dialog | history table + manage page with timeline-style rows; operator timeline in /ops/deliveries; no dialog | Partial |
| Historical chart (bars + dashed average + band, data table, reproducibility box, CSV) | yes | yes | Matches |
| Prepare / Community / Sources / Settings / Setup | yes | yes; settings lacks language and "export/delete" (those live on the subscription link) | Partial |
| Operator console incl. pipeline checks with icon + word | yes | yes (8 checks) | Matches |
| Dark theme | yes | tokens reused; one dark screenshot taken | Matches (lightly verified) |
| Mobile 390 / 320: no horizontal scroll, targets >= 24 px | verified in prototype | re-verified in the real app on 10 routes at 320 and 390 px (e2e) | Matches |
| Contrast | 108 token pairs checked in design | tokens unchanged; **contrast was not re-measured on the built pages** | Not re-verified |

Screenshots: `app-map-garissa-flood-desktop.png`, `app-map-nairobi-guidance-desktop.png`, `app-map-stale-desktop.png`, `app-map-kisumu-desktop-dark.png`, `app-map-kisumu-320.png`, `app-map-kisumu-mobile.png`, `app-alert-new-320.png`, `app-alert-new-mobile.png`, `app-ops-deliveries-desktop.png`. Corresponding design shots: `map-garissa-flood-desktop-light`, `map-stale-desktop-light`, `map-kisumu-mobile-light`, `alerts-new-mobile-light`, `ops-pipeline-desktop-light`.
