# ClimatePulse — information architecture (Phase A)

Sitemap diagram: [`ia-sitemap.svg`](ia-sitemap.svg). Inventory of routes is in `prototype/app.js` (hash routes).

## Principles
1. **Place first.** Every public page is understood relative to a chosen county/subcounty; the choice persists across pages.
2. **Three voices, three sections.** Official warnings, forecast guidance and community observations are never mixed in one list.
3. **Provenance before prose.** Each risk shows source, published, valid, coverage and confidence in a fixed order.
4. **Map is a view, not a dependency.** Everything on the map is also in a list (Lite mode) and in the selects/search.
5. **No account to read; account only for operators.** Alerts need contact details only, no password.

## Per-role navigation
| Area | Public (farmer, school, business, community) | Operator (county / NGO) |
|---|---|---|
| Primary | Map · Sectors · Alerts · History · Prepare · Community | same, plus **Operator** |
| Secondary | Sources · Settings · Setup guide | Source health · Alert pipeline · Moderation · Audit log · Sign out |
| Mobile bottom bar | Map · Sectors · Alerts · Prepare · More | same |
| "More" menu | History · Community · Sources · Settings · Operator · Setup guide · State gallery | |

## Routes (prototype)
`#/map[/:county[/:subcounty]]` · `#/sector/{farmer|school|business|community}` · `#/alerts` · `#/alerts/new` · `#/alerts/history` · `#/history` · `#/prepare` · `#/community` · `#/community/new` · `#/sources` · `#/settings` · `#/start` · `#/states` · `#/ops-login` · `#/ops[/{pipeline|moderation|audit}]`

## Content model (drives Phase B schema)
| Entity | Key fields | Data classification |
|---|---|---|
| Place | county, subcounty, centroid, gazetteer id | reference |
| Source | name, class (`official`/`guidance`/`community`), cadence, stale threshold, terms status, last success | reference |
| IngestedMessage | raw CAP XML, checksum, validation result per check | officially published |
| Risk | class, hazard, level 1–4, place coverage (polygon), published, valid from/to, certainty text, plain-language why, actions per sector, source, **data class** | officially published / mock integration / verified historical |
| Subscription | place, hazards, min level, channels, language, consent timestamp | user-submitted |
| Alert + Delivery | risk id, class, per-channel status, attempts, provider reason | system |
| Observation | place, type, text, status (unverified / reviewed / rejected), reviewer | user-submitted |
| AuditEntry | actor, action, time | system |
| HistorySeries | dataset, version, place, aggregation, baseline, checksum | verified historical |

## Level mapping (documented rule)
CAP severity → ClimatePulse level: Minor → 1 *Be aware*; Moderate → 2 *Be prepared*; Severe → 3 *Take action*; Extreme → 4 *Act now*. Issuer-specific colour codes (if any) are shown verbatim in the original CAP view and never overridden. Model guidance gets an **indicative** level by transparent thresholds and is shown hollow and dashed; it never increases the "highest official warning" banner.

## Labelling rules
- `class=official` requires: a validated CAP message from an allow-listed sender. Nothing else can carry the Official style.
- `class=guidance` always shows the phrase "not an official warning" in header and footer.
- Every fixture shows a **Synthetic example** chip; data classification is on every card.
