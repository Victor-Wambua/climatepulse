# ClimatePulse — design review against requirements (Phase A)

Status legend: **Met** (designed and exercised in the prototype), **Partial** (designed, with a stated gap), **Deferred** (Phase B / needs external dependency).

## Spec functional areas
| Req | Status | Evidence / gap |
|---|---|---|
| A Location weather (county, subcounty, search, current + forecast, history where licensed) | **Partial** | Search, county and subcounty selects, locate-once, conditions + 7-day table (mock model fixture), history. Subcounty data exists for 6 of 20 demo counties; production needs a gazetteer/boundary dataset (licence unverified). Provider adapters are designed, not built. |
| B Hazard monitoring (heavy rain, flood, drought, heat, wind, storm) | **Met (design)** | Six hazard layers with icons; cards and map for each. |
| C Risk dashboard (category, source, publication, validity, coverage, confidence, precautions, stale) | **Met** | Fixed card anatomy; stale treatment; click-through asserts fields on every official card. |
| D Sector views | **Met (design)** | Four views. Farmer/school/business text is placeholder; production content must come from approved sources. |
| E Alert engine (subscriptions, categories, email, SMS adapter, history, delivery, only valid inputs) | **Met (design)** | Form, rules, six-check pipeline, delivery statuses and details; SMS sandbox. No engine built. |
| F Data integration (official/reliable, no restricted scraping) | **Partial** | Source research and licensing reality in `product-brief.md`; KMD terms unknown; adapters and agreements are Phase B/external. |
| G Historical intelligence (reproducible) | **Met (design)** | Parameters, dataset version, checksum, data table. Real datasets not integrated (CHIRPS v3 adapter is Phase B). |
| H Preparedness info + official contacts (cite sources) | **Partial** | Layout and flags built; **content is draft and contacts are explicitly unverified**; needs a named reviewing authority. |

## "Acceptable when" list
| Criterion | Status |
|---|---|
| Official-source data shown with attribution | Met in design (issuer, source line, link-out, original CAP view). Real attribution wording depends on KMD terms. |
| Forecast timestamps visible | Met (published, valid from→to, relative times, model run age). |
| Stale data identified | Met (per card, per marker, banner, ops). |
| Alerts only from valid inputs | Met in design (pipeline and rules); engine and tests are Phase B. |
| Location subscriptions | Met in design and prototype. |
| Notifications logged | Met (history, details, audit). |
| Risk explanations understandable | Met in design ("What this means" per card); needs user testing for comprehension. |
| Data gaps disclosed | Met (data-gap section, sources page, empty/stale text). |
| Historical comparisons reproducible | Met in design (checksum demonstrated on fixtures). |
| No unverified AI forecast as official warning | Met: enforced by data class, header wording, hollow/dashed styling, and a click-through assertion across all places and windows. |

## Studio Phase A checklist
Brief with research ✓ · journeys ✓ · IA with diagram ✓ · wireframes (6 pages + PNG) ✓ · design system + tokens (CSS/JSON) ✓ · screen specs ✓ · responsive ✓ · accessibility ✓ · prototype ✓ · hi-fi gallery (light + dark, desktop + mobile) ✓ · screenshots ✓ · distinct identity ✓ · verification ✓.

## Honest gaps and risks
1. **No live data.** Nothing was fetched from a live API beyond research reading; the model, rainfall and outlook data are fixtures. No claim that any integration works.
2. **KMD redistribution terms unknown.** The CAP feed's `copyright` field says "public domain", but no terms page was found; written confirmation is a launch prerequisite. The KMD report's text may be reproduced only for educational/non-profit use with acknowledgement.
3. **Free-tier limits:** Open-Meteo's free API is non-commercial and forbids subscription apps; a commercial ClimatePulse needs a paid plan or an alternative. ECMWF open data is permissive but heavy and short-archive.
4. **Official-feed fragility:** the KMD feed exposes only 5 items and two candidate URLs were seen; the design assumes ClimatePulse archives what it ingests and shows feed-health.
5. **Content not reviewed:** preparedness guidance, planting guidance, emergency contacts and Kiswahili strings are placeholders needing authoritative review.
6. **Map is schematic** (not survey-grade; boundary licence not verified); no zoom, only pan on phones.
7. **Not tested with real users, screen readers, colour-blind participants or real low-end devices**; performance targets are targets.
8. **Legal:** Data Protection Act points are from secondary sources and not from the statute text; no compliance claim is made. Liability wording needs counsel.
9. **Prototype reliability:** observations persist in memory only; clock is fixed.
10. Level mapping from CAP severity is a design decision to confirm with KMD (their own colour/level codes may differ).

## Open questions (non-blocking for design completion)
- Will KMD agree to a data-use/attribution arrangement and, ideally, a direct CAP subscription? (Gate for production use of official feeds.)
- Which authority will review preparedness text and contact lists (NDOC, Kenya Red Cross, county)?
- Commercial licensing path for weather model data (paid provider vs self-hosted ECMWF/open models)?
