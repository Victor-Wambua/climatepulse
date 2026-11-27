# Pilot plan (nothing here is claimed to have happened: no pilot has been run)

## 1. Pilot guide
**Goal:** test whether location-specific, provenance-labelled information is understood and used by one county disaster office or NGO and 2-3 user groups (farmers, a few schools, a small logistics firm) — as a *complement* to KMD/NDOC, never a replacement.
**Preconditions (blockers):** (a) written KMD confirmation of CAP redistribution + real sender identifiers; (b) a licensed boundary dataset or agreed county reference method; (c) a named reviewer for guidance text and contacts; (d) a real email/SMS provider contract (cost approval); (e) counsel review of disclaimers and Data Protection Act obligations; (f) a weather-model plan that allows the pilot (Open-Meteo free tier only if strictly non-commercial). Until then the pilot may run **only on synthetic data** as a usability test.
**Duration:** 8-12 weeks, one rainy season. Weeks 1-2 setup; 3-10 live (or synthetic) use; 11-12 review.

## 2. Onboarding a county/NGO
1. Agree scope, data-sharing and disclaimer text. 2. Admin creates the organisation (counties in scope) and operator users. 3. Operators enrol TOTP, read the USER-GUIDE. 4. Configure sources (allow-listed senders, stale thresholds). 5. Dry run with synthetic CAP fixtures: ingest, alert, delivery, retry, moderation. 6. Review/approve guidance entries and verify contacts with named sources. 7. Soft launch to a small subscriber group.

## 3. Support workflow
Channel: shared inbox + phone for operators. P1 (wrong/missing warning, stale source, alert failure): acknowledge 30 min, fix or workaround same day, written note. P2 (UI bug, delivery issue): 2 working days. P3: weekly batch. Every incident logged with source, message id, delivery ids (all in `/ops`). Post-incident review for any P1. Users are always told to follow KMD/NDOC/county instructions first.

## 4. Success metrics (to be measured in the pilot; targets are hypotheses)
Provenance fields present on 100 % of displayed risks (checked automatically); 0 model-derived items sent as official (enforced + monitored); source freshness (% time non-stale); ingest-to-display latency vs publish time; delivery success rate and median time to `sent`; subscriber retention at 4/8 weeks; comprehension test (can a user say who issued it, until when, what to do) target >= 80 %; operator time to review observations.

## 5. Feedback collection
In-app link to a short form per card (clear? useful? what did you do?), monthly operator interview, SMS/email 3-question survey after an event, moderation notes, support log themes.

## 6. Risk register
| Risk | L | I | Mitigation |
|---|---|---|---|
| KMD terms not granted | M | H | stay link-out + attribution; ask for direct CAP subscription; keep synthetic mode |
| Wrong/late warning blamed on ClimatePulse | M | H | disclaimer, source/time on every card, stale banners, no alerts from stale sources, audit trail |
| Guidance mistaken for official | M | H | three visual voices, labels, tests; comprehension testing |
| Delivery failures (SMS/email) | H | H | delivery status, retries, multi-channel, honest "can fail" copy, SMS provider SLA |
| Personal data exposure | L | H | minimisation, encryption of phone, export/delete, access control, backups encrypted |
| Free-tier licence breach | M | M | live fetch OFF; ack flags; paid plan decision before commercial use |
| Community misinformation | M | M | unverified label, moderation, no alerting from observations |
| Low trust/uptake | M | M | co-design with county office, Kiswahili review |
| Single-developer key-person risk | H | M | docs, tests, simple stack |

## 7. Liability and disclaimer approach (for counsel to review)
Informational decision support; not an issuing authority; official instructions prevail; no guarantee of delivery/timeliness/accuracy; "not an official warning" on all non-official classes; the issuer's original message governs; limits of liability and indemnities to be drafted by counsel and agreed in the pilot MoU. No warranty claims beyond what upstream providers give.

## 8. Business model (hypothesis, unpriced)
* NGO/county deployments (annual licence + onboarding) — the likeliest first revenue.
* Agri subscriptions (SMS/email, sector guidance) — requires a commercial weather-data licence (not free Open-Meteo) and reviewed agronomy content.
* Enterprise weather intelligence / insurer analytics (history, API) — needs licensed datasets.
* Notification API for third parties where licences permit redistribution.
Unit economics are unknown: SMS cost per message, data licence cost and hosting are not yet quoted. No revenue or customer claims are made.

## 9. Impact metrics (only after a pilot)
Households/schools/businesses reached with an official warning; time from official issue to subscriber `sent`; actions reported taken (survey); losses avoided are **not** claimed without independent evidence; equity: share of users on feature phones/SMS, language split.
