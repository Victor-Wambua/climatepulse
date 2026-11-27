# ClimatePulse — accessibility (Phase A)

Target: **WCAG 2.2 AA** (design intent; no conformance claim). Verified items below were executed against the prototype; unverified items are listed as gaps.

## Colour and contrast (verified by script)
`tools/contrast.mjs` computes real WCAG 2.x contrast.
- **Token pairs:** 108 checked across light and dark (text ≥ 4.5:1, UI/graphics ≥ 3:1): **0 failures**. Examples (light): ink/paper 14.82, ink-2/paper 7.65, on-r3/r3 5.62, on-r2/r2 6.89, on-r1/r1 9.56, on-r4/r4 10.99, on-official/official 16.21. Dark: ink/paper 15.84, on-r3/r3 6.22, on-r2/r2 7.20. Lowest passing pair: dark bad/bad-soft 4.62 (min 4.5).
- **Rendered text:** 11,920 computed text samples (28 route/state variants × light/dark × desktop/phone) compared with resolved background: **0 below threshold** (3:1 for large text).
- **Not covered by the DOM scan:** digits drawn inside SVG map markers (checked through the token pairs `on-rN/rN` instead) and text on gradients/hatch patterns (hatch strips and stale hatching carry no text).
- Two level fills (r1 yellow, r2 orange) are below 3:1 against the white card in light mode **as flat fills**; every marker/badge therefore carries a 2 px dark outline and a word/number, and these fills are not required pairs. Decorative map borders are not information-bearing.

## Colour-blind safety
Risk level is encoded redundantly: **shape** (circle/triangle/diamond/octagon), **digit**, **word**, **hatch density** (strip and map polygon), and provenance by **border style** (solid/dashed/dotted) and **fill vs hollow**. Simulation (Machado 2009 matrices, protan/deutan/tritan, both themes) of the four level fills gives minimum pairwise ΔE76 of **10.9** (r1 vs r2 under deuteranopia in dark), i.e. adjacent levels are close for some users, which is exactly why colour is never the only cue. Real-user testing with colour-blind participants has **not** been done.

## Keyboard and focus (verified by click-through)
Skip link is the first tab stop; visible 3 px focus ring on all controls (`:focus-visible`); combobox supports ArrowUp/Down/Enter/Escape; map markers are focusable `role=button` with descriptive `aria-label` and respond to Enter/Space; dialogs use native `<dialog>` (focus trap, Escape closes, focus returns to the opener); route changes move focus to the page `h1` (not on first load); first invalid field receives focus on submit errors.

## Structure and semantics
One `<main>`, one `h1` per route (checked on 17 routes), landmarks (header, nav ×2, main), tables with `caption`/headers, native form controls with associated labels (checked), `aria-pressed` on toggle buttons, `aria-current` on navigation, `role=status` toasts, `role=alert` for provider-down banner, `aria-busy` skeletons, `aria-invalid` and inline error text on invalid fields, `lang` set (and switched for Kiswahili).

## Non-visual alternatives
Map → county list (Lite mode) and search/selects. Chart → data table. Hatch/shape meanings stated in legend and card text. Icons have text next to them or `aria-hidden`.

## Targets, zoom, motion, text
Automated check: **all links/buttons/selects/inputs ≥ 24×24 CSS px** (WCAG 2.5.8) on 6 routes × 4 viewports (inline text links exempt); primary controls are 44 px. Reflow verified with no horizontal page scroll at 320, 390, 820 and 1440 px on all routes. Text can scale (rem units); reduced-motion respected. Forms avoid timeouts; errors are described in text.

## Language and plain words
Short sentences, verbs for levels ("Be prepared"), explicit "not an official warning". Kiswahili strings are a **draft** requiring native/KMD review; further languages (e.g. Somali, Luo) are out of scope for MVP.

## Gaps (honest)
- No testing with screen readers (VoiceOver/NVDA/TalkBack), switch access or real colour-blind users.
- Map marker density in the west cluster is high; touch accuracy on phones should be tested; the list alternative exists.
- Contrast results use WCAG 2.x ratios; APCA not evaluated.
- Audio/voice or USSD channels for low-literacy users are not designed (Phase C idea).
