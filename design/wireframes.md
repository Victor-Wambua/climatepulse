# ClimatePulse — wireframes (Phase A)

Low-fidelity, grayscale, browser-rendered, annotated. Source: `tools/build-wireframes.mjs`. Open `wireframes/index.html` (PNG next to each page).

| # | File | Covers |
|---|---|---|
| 01 | `wireframes/01-onboarding-auth.html` | 3-step onboarding (desktop + mobile), operator sign-in with MFA |
| 02 | `wireframes/02-map-dashboard-navigation.html` | Core map screen (desktop and mobile), navigation inventory |
| 03 | `wireframes/03-risk-cards-alert-flow.html` | Three card voices, stale/error/offline/all-clear, subscription form and alert-engine rules |
| 04 | `wireframes/04-sector-views.html` | Farmer, school, business, community |
| 05 | `wireframes/05-alerts-history-reports.html` | Alert history + delivery status, historical comparison and reproducibility, export |
| 06 | `wireframes/06-data-entry-admin-states.html` | Observation form, operator console, settings, Lite mode, loading/empty/error/success states |

## Layout decisions the wireframes fix
- **Desktop:** left rail (84 px) + map column + 440 px persistent location panel. The panel is the product; the map is the way in.
- **Mobile:** search and selects first, then time/layer controls, then map (pannable, hideable), then the location panel as normal page flow (a bottom-sheet drag gesture is deliberately deferred: drag sheets are hard to use with screen readers and unreliable on low-end browsers). Bottom tab bar with 5 items.
- **Order inside the panel is fixed:** status banner → Official → Guidance → Conditions/7-day → Community → Data gaps.
- **Cards have one anatomy** across voices; only the frame, header and level glyph change.
- **Time window** is a first-class control because warnings are about *when*.
