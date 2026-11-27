# ClimatePulse — design system (Phase A)

Source of truth: `design-tokens.json` → generated `design-tokens.css` (and `prototype/tokens.css`) via `tools/tokens.mjs`. Specimens: `hifi/components.html`, `hifi/tokens.html`.

## Identity
**Chart-room, not dashboard.** Survey-chart paper (cool grey-blue), deep ocean-ink navy, **isobar contour lines** as the brand motif (decorative arcs behind the map), and a **pulse-line pin** logo (`hifi/logo.svg`): a map pin whose interior is a pulse trace, with a faint isobar arc. Distinct from the sibling products: BizLedger (warm ledger paper, ochre double rule) and TenderLens (procurement dashboard).

## Colour
Two palettes (light, dark) with identical token names. Highlights (full list in `hifi/tokens.html`):
| Token | Light | Dark | Use |
|---|---|---|---|
| `paper` / `surface` / `sunken` | #F2F5F8 / #FFFFFF / #E4EAEF | #0A1620 / #11222F / #0C1A25 | page, cards, wells |
| `ink` / `ink-2` | #0E2233 / #3A5063 | #E7F0F6 / #A9BDCC | text |
| `brand` | #0B4F6C | #6CC3E0 | actions, selection |
| `official` / `on-official` | #0E2233 / #FFFFFF | #E7F0F6 / #0E2233 | official-warning header (solid, heaviest element) |
| `guide`, `guide-soft` | #3F4C8A, #E8EBF7 | #9DAAE0, #1A2140 | forecast guidance (cool, dashed) |
| `comm`, `comm-soft` | #7A5420, #F5EEDF | #D2AB66, #2A2112 | community (warm, dotted) |
| `r0…r4` | green-soft, #F2C14E, #EE8A2B, #C2301D, #6A1B58 | brighter variants | warning-level fills |
| `stale` | #5C5646 | #C4BDA8 | stale/last-known |
Rule: **risk colour is never alone.** Level = shape + digit + word + hatch density (see below).

## The warning ladder
| Level | Name (EN / SW draft) | Shape | Hatch strip | CAP severity |
|---|---|---|---|---|
| 0 | No warning / Hakuna onyo | dashed ring + check | – | – |
| 1 | Be aware / Fahamu | circle | sparse dashes | Minor |
| 2 | Be prepared / Jitayarishe | triangle | medium | Moderate |
| 3 | Take action / Chukua hatua | diamond | dense | Severe |
| 4 | Act now / Chukua hatua sasa | octagon | solid | Extreme |
Swahili labels are a **draft** to be reviewed by a native speaker and KMD terminology.

## Three provenance voices
| Voice | Frame | Header | Level glyph | Wording |
|---|---|---|---|---|
| **Official warning** | 2 px solid, `official` | solid filled band, seal icon | **filled** shape | "Official warning · issuer" |
| **Forecast guidance** | 2 px **dashed**, `guide` | light band, model icon | **hollow** dashed shape, "Indicative level" | "Forecast guidance — not an official warning" (header + footer) |
| **Community observation** | 2 px **dotted**, `comm` | warm band, people icon | none | "Unverified community observation" |
Map equivalents: solid-bordered hatched polygon (official), dashed ellipse (guidance), markers filled vs hollow-dashed.

## Typography
Display: `"DIN Alternate","Bahnschrift","Roboto Condensed","Arial Narrow"` (system, condensed, tabular numerals for levels, times and quantities). Body: system sans. **No web fonts** (bandwidth). Scale: 13 / 14 / 16 (body) / 17 / 20 / 27. Line height 1.5 body, 1.2 headings.

## Spacing, shape, elevation
4-pt scale (4, 8, 12, 16, 24, 32, 48). Radius 4 / 8 / 14. Borders carry meaning (solid/dashed/dotted) so shadows are used only for popovers/toasts.

## Iconography
Inline SVG sprite (24 px grid, 1.8 px stroke, round caps): hazard icons (rain, flood, drought, heat, wind, storm), provenance icons (seal, model, comm), status icons (clock, check, x, warn, info, wifi-off), UI icons. Icons always accompany text.

## Components
Header with search combobox + county/subcounty selects · left rail / bottom tab bar · segmented control · hazard-layer chips · map (SVG) with marker, polygon, ellipse, legend · risk card (3 voices) · status banner · stale bar · fact list (`dl`) · chips (status, provenance, synthetic) · tables with captions · tabs · form field (label, hint, error with icon) · option chips (checkbox/radio) · dialog (native `<dialog>`) · toast (`role=status`) · timeline · skeleton · tercile bar · rainfall chart (bars + dashed average + shaded range + hatched in-progress bar) · KPI tiles.

## Charts
Bars (this season) + dashed line (average) + shaded band (10th–90th percentile): encodings differ by **form** (bar / dashed line / area), not only colour; the in-progress bar is hatched and labelled; a **data table** alternative is always available; title states the takeaway ("149% of average").

## Maps
Schematic outline (not survey-grade; boundary licence unverified). Pannable on phones (`overflow:auto`), hideable, with list alternative. Markers have 24 px+ hit areas; labels ≥ 11 px at the mobile scale.

## Motion
None essential. Skeleton shimmer is disabled under `prefers-reduced-motion`.

## Content design
Plain words; short sentences; level names are verbs ("Be prepared", "Take action"); always say **who**, **when**, **where**, **how sure**, **what to do**. "No warning" copy always adds "this does not mean there is no risk". Times are EAT with relative offsets.

## Implementation handover
Use `design-tokens.css` custom properties directly. Components map to classes in `prototype/styles.css` (`.card.official|.guide|.comm`, `.lvbadge`, `.lv`, `.banner`, `.chip`). Dark mode via `prefers-color-scheme` and `[data-theme]` override.
