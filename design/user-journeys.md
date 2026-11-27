# ClimatePulse — user journeys (Phase A)

All people, places and events below are **synthetic**. Screen names refer to `prototype/` routes.

## Personas (synthetic)
| Persona | Context | Needs | Constraints |
|---|---|---|---|
| **Wanjiru**, smallholder farmer, Kakamega | Android entry phone, Kiswahili first, data bundles by the day | Is heavy rain coming; when to plant/harvest; what to do now | Low bandwidth, limited literacy in English, SMS more reliable than data |
| **Mr Otieno**, school head, Kisumu East | Shared phone and a laptop in the office | Outdoor-activity and travel risk before assembly; evidence to decide with the county education office | Cannot afford wrong "all clear"; must show reasons |
| **Faith**, logistics manager, Nairobi | Desktop + phone; fleet on A109 and western routes | Which corridors are disrupted and when | Needs time windows and "who said so" |
| **Chief Abdi**, community leader, Garissa riverine area | Basic phone, WhatsApp, relays information to households | Flood warning, what to tell people, emergency contacts, report river rising | Wrong information could cause harm; must not look official when it is not |
| **Achieng**, county disaster office operator, Kisumu | Desktop, MFA | Is the feed healthy; what was sent and did it arrive; moderate community reports | Accountability and audit |
| **NGO analyst** | Desktop | Compare this season to history; reproducible numbers | Needs sources and parameters |

## J1 First visit and location (Wanjiru)
1. Opens the link on a phone, **Lite mode suggested** if Data Saver is on. Map or list loads with the last-chosen county (or Kisumu in the demo).
2. Searches "Kakamega" (suggestion list, keyboard or tap), or uses the County and Subcounty selects, or "Use my location once".
3. Sees the **highest official warning** banner, then **Official warnings**, then **Forecast guidance (not an official warning)**.
4. Opens Sectors → Farmer: rainfall outlook probabilities, planting guidance, drought prep.
*Edge cases:* no subcounty data (county-level disclosure); stale data (J7); search no-match message; location permission refused (falls back to search).
*Success:* user can say who issued the warning, until when, and one thing to do.

## J2 Receive and act on an official warning (Wanjiru, Chief Abdi)
1. KMD publishes a CAP message → ingest validates (schema, allow-listed sender, status *Actual*, not expired, area resolves, not duplicate) → risk created → matching subscriptions queued.
2. Alert arrives by SMS (sandbox in prototype) and email; text says "OFFICIAL WARNING" with issuer, level word and end time, and a short link.
3. Opens the link: card shows Level, source, published, valid, coverage, confidence and **farmer** actions; **View original CAP** is one tap.
4. Chief Abdi copies the plain-text summary (Copy text) for his WhatsApp group; the text begins "OFFICIAL WARNING".
*Edge cases:* SMS fails → history shows Failed with attempts (J8); update/cancel messages replace the earlier card; Exercise/Test messages are rejected.

## J3 School decision (Mr Otieno)
Sectors → School: banner "Outdoor activity risk: Take care…" derived **only from official warnings**; checklist; travel and access list showing flood warnings and *unverified* community reports under a separate heading; he copies text for parents. The page states that ClimatePulse does not decide closures.

## J4 Business corridors (Faith)
Sectors → Business: corridor rows with level badges (shape+word), disruption cards with business actions, "Add a site" (Phase B). She subscribes for Rain/Flood at Level 2+ by email for Kisumu and Nairobi.

## J5 Subscribe (all)
Alerts → New: county/subcounty, hazards, minimum level, message types (official always on; guidance digest opt-in and labelled), channels (email, SMS sandbox), language, consent. Inline validation (Kenyan phone format, email format, at least one hazard/channel, consent). Success toast and a queued test message; subscription appears in the list; removal requires confirmation.

## J6 Report an observation (Chief Abdi)
Community → Report: county, type, 10–280 characters, no phone/ID numbers (blocked with message). It appears immediately as **Unverified community observation** (dotted card). An operator may mark it *Reviewed* (still "not an official warning") or reject it. It never creates an alert.

## J7 Stale data and provider outage (everyone)
Scenario "Stale data" / "Provider down": cards keep their content but gain a hatched background, a "last known" chip and a bar stating last successful check and expected cadence; markers gain a stale badge; a banner explains and points to official channels. Scenario "Offline": banner with saved-copy time. Nothing stale is styled as current.

## J8 Delivery failure (Wanjiru, Achieng)
Alerts → History: row shows per-channel status chips (Delivered / Sent (not confirmed) / Queued / Failed / Bounced / Held). Details dialog shows timeline, attempts, provider reason and Retry. The operator console lists alerts with delivery problems.

## J9 Historical comparison (NGO analyst)
History: choose place and comparison (1991–2020 average, 2023, 2019). Sees season-to-date percentage of average with plain words, chart plus data table, reported impacts (source credited) and a **reproducibility** box (parameters, dataset/version, checksum, copy query, export). Same parameters give the same checksum.

## J10 Operator day (Achieng)
Sign in with email, password, TOTP. Source health (OK / Stale / Failing). Alert pipeline shows each incoming message and the six checks with reasons for rejection. Moderation queue (approve/reject; audited). Audit log lists who did what.

## J11 Privacy and deletion
Settings → Export my data / Delete my data (type DELETE). Location is used once to pick a county and not stored as coordinates.
