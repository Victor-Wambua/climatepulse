# ClimatePulse — screen specifications (Phase A)

Enough to implement without guessing. "API" lists the data each screen needs in Phase B (names indicative). Prototype route in brackets. All text must be escaped on output.

## Global shell
Skip link; simulated-prototype bar (prototype only); header (brand, search combobox, locate-once button, county select, subcounty select, language, theme); left rail (≥ 900 px) or bottom tab bar; persistent disclaimer strip; native dialog; toast region (`role=status`). **Search:** `role=combobox`, `aria-expanded`, listbox of ≤ 8 matches (county and subcounty), arrow/Enter/Escape, "No match" message. **Locate:** dialog explains one-time use, rounding and non-storage; falls back to search on refusal.

## S1 Map and location panel [`#/map/:county/:subcounty`]
- **Purpose:** know the official risk for a place now and in the next 7 days.
- **Controls:** time window (Now/24 h/3 days/7 days, default 3 days), hazard layer chips (All + 6), Hide map, Lite mode.
- **Map:** schematic SVG; per county marker = highest *official* level in window/layer (filled shape + digit); if none and guidance exists, hollow dashed marker; else dashed ring with check; stale badge if any contributing source is stale. Official polygons (solid, hatched by level, tag "OFFICIAL · Ln"); guidance ellipses (dashed, tag "GUIDANCE · Ln" when large). Marker `aria-label` states place, class, level word and staleness.
- **Panel order:** breadcrumb → h1 → actions (Alert me, Sector view) → scenario banners → status banner → Official → Guidance → Conditions + 7-day table → Community → Data gaps.
- **Risk card fields (all required):** voice band, level glyph + word, hazard + relative time, title, Source, Published, Valid, Coverage, Confidence (certainty + plain uncertainty), Data class, "What this means", "What to do" (sector-aware), CAP link (official), Alert me, Copy text, disclaimer. **Data class is displayed on every card.**
- **Empty:** "No active official warning… does not mean no risk". **Loading:** skeleton + `aria-busy`. **Error/offline/stale:** see S14.
- **Data gaps:** station distance, subcounty availability, polygon edge caveat.
- **API:** `GET /places?q=`, `GET /places/:id/risks?window=&layer=`, `GET /places/:id/conditions`, `GET /places/:id/observations`.
- **Lite mode:** table County | Official | Guidance sorted by level; links open the panel.

## S2 Sector views [`#/sector/{farmer|school|business|community}`]
Location select persists. **Farmer:** tercile outlook bar (text labels), planting/harvest/drought guidance from approved cited sources (placeholder in prototype), cards with farmer actions. **School:** outdoor-activity verdict from official warnings only (None / Take care / Avoid), checklist, travel and access list (flood/heavy-rain items and *unverified* observations separated). **Business:** corridor table with level badges, facility checklist, "Add a site" (Phase B), disruption cards. **Community:** flood preparedness, contacts, cards, observations.

## S3 Alerts [`#/alerts`, `/alerts/new`, `/alerts/history`]
- **List:** subscriptions with hazards, min level, message types, channels (SMS labelled sandbox), language; Remove with confirmation.
- **Form fields & validation:** county (required); subcounty (optional; disabled when none); hazards (≥ 1); min level 1–4; official always on; digest opt-in; channels (≥ 1); email regex when email; Kenyan mobile `^\+254[17]\d{8}$` when SMS; language; consent (required). Errors: inline text with icon, `aria-invalid`, focus first invalid, toast.
- **Success:** subscription added, test message queued (sandbox), toast.
- **History table:** ID, type chip (Official / Guidance digest), subject, place, hazard, level, per-channel status chips, created, Details.
- **Details dialog:** timeline (created from validated input → per-channel attempts/status/provider reason), Retry for failed/bounced.
- **Statuses:** queued, sent (not confirmed), delivered, failed, bounced, held/suppressed (reason).
- **Engine rules:** alert only from an Accepted ingest result; Exercise/Test/expired/unknown sender/invalid XML rejected; guidance only as opt-in digest; Level 3–4 bypass quiet hours; dedupe/updates referencing prior message ids.
- **API:** `POST /subscriptions`, `GET/DELETE /subscriptions/:id`, `GET /alerts`, `GET /alerts/:id/deliveries`, `POST /alerts/:id/retry`.

## S4 Historical comparison [`#/history`]
Place select; compare select (average / 2023 / 2019). Summary sentence (season to date % of average with plain-words verdict), bar+line+band chart (in-progress bar hatched), data table (details), reported impacts (source credited; empty-state wording), reproducibility box (parameters JSON, dataset/version, checksum, Copy query, Export CSV). Reproducibility rule: result checksum = hash(parameters + series + baseline); identical inputs → identical checksum. **API:** `GET /history?dataset=&place=&season=&compare=` returns series + checksum.

## S5 Prepare [`#/prepare`]
Accordion of safety guidance (reviewer and source lines; "pending" until approved), emergency contacts with **Unverified** chip until a named official source is cited. Contacts never hard-coded without a source.

## S6 Community [`#/community`, `/community/new`]
List of cards (unverified / reviewed / rejected) each carrying "not an official warning". Form: county, type, text 10–280, PII guard (blocks 9+ digit sequences), counter, photo disabled in prototype (Phase B: magic-byte check, size limit, re-encode, strip EXIF). Success toast explains status.

## S7 Sources [`#/sources`]
Three-voice legend, source table (voice, cadence, last checked, terms status, data class), privacy summary, limits/disclaimer.

## S8 Settings [`#/settings`]
Language (EN / Kiswahili draft), theme (auto/light/dark), Lite mode, SMS quiet hours (L3–4 exempt), Export my data, Delete my data (type DELETE; mismatch shows error).

## S9 Setup guide [`#/start`]
Step 1 county/subcounty (+ locate once), step 2 sector, step 3 optional email (validated) or Skip. Ends on the chosen place.

## S10 Operator sign-in [`#/ops-login`]
Email, password (≥ 12), TOTP (6 digits). Errors inline; failed attempts audit-logged and rate-limited in Phase B.

## S11 Operator console [`#/ops`, `/ops/pipeline`, `/ops/moderation`, `/ops/audit`]
KPI tiles; source health (OK/Stale/Failing) and ingest log; pipeline cards (message id, 6 checks each pass/fail with icon+word, result); moderation queue (Mark as reviewed, Reject; audited); audit table; Sign out.

## S12 State gallery [`#/states`]
Reference for loading, empty, error, offline, success, validation, stale, warning ladder.

## S13 Not found
Friendly message and link to the map.

## S14 System states (scenario control in prototype)
**Stale:** per-card bar (last check, expected cadence, "last known" chip), hatched background, marker badge. **Provider down:** `role=alert` banner plus stale treatment. **Offline:** banner with saved copy time. **Loading:** skeletons. **All clear:** statement that absence of warnings is not absence of risk.
