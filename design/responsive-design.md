# ClimatePulse — responsive design (Phase A)

Mobile-first for low-end Android; desktop for county/NGO operators. Verified widths (automated click-through + overflow checks): 1440, 820 (tablet), 390 and 320 (phones).

| Breakpoint | Layout |
|---|---|
| < 900 px | Single column. Protobar compact. Header: brand + EN + theme; search and county/subcounty selects on their own full-width rows. Bottom tab bar (Map, Sectors, Alerts, Prepare, More). Map in a pannable box (min-width 500 px scale so labels stay ≥ 11 px) followed by the location panel as ordinary page flow. Hazard-layer chips and time controls scroll horizontally in a single row. Grids collapse to one column. |
| 900–1180 px | Left rail + map + 380 px panel. |
| ≥ 1180 px | Left rail + map + 440 px panel; max content width 1100 px on non-map pages. |

## Low-bandwidth and low-end device behaviour
- **Lite mode** (user setting, auto-suggested when `navigator.connection.saveData` is true): no map; county table sorted by highest level; same panel. Persisted locally.
- **Hide map** toggle for one-off data saving.
- No web fonts, no CDN, inline SVG sprite, no images on the core path. Prototype payload: HTML + CSS + 2 JS files, about 44 KB gzipped in total (measured with gzip on the files; not measured on real devices or networks).
- Targets for Phase B (to measure, not claims): first useful content < 3 s on a 3G profile; JS < 150 KB gzipped; works with JS-light server-rendered fallback for the risk list; SMS path for the headline warning.
- **Offline:** banner with saved-copy time; service-worker caching is Phase B.

## Touch and input
Buttons, selects and tabs are designed at 44 px; the automated check enforces ≥ 24 px for every control (WCAG 2.5.8); map marker hit areas are 48 viewBox units (about 24–38 px depending on scale). Numeric input modes for phone and email. No hover-only information; no drag-only gestures (bottom-sheet drag deliberately avoided).

## Orientation and zoom
Layouts reflow at 320 px without horizontal page scroll (verified; map, tab strips and tables scroll inside their own container). 200% browser zoom was not separately tested. Safe-area inset respected on the tab bar.
