# ClimatePulse — product brief (Phase A)

Status: design phase. Every record in the prototype is **synthetic demonstration data**. Nothing here is a compliance claim. ClimatePulse **complements, and never replaces,** the Kenya Meteorological Department (KMD), the National Disaster Operations Centre and county disaster teams.

## 1. What and for whom
ClimatePulse turns authoritative weather and hazard information into **localised, plain-language actions**: "what is the official warning for my subcounty, how sure is it, when does it end, and what should a farmer / school / business / household do". It is a **map-led early-warning interface**, not a generic forecast app.

Primary users
- **Smallholder or commercial farmer** on a low-end Android phone, patchy data, English or Kiswahili. Needs rainfall outlook, planting/harvest/drought guidance.
- **School head or county education officer**: outdoor-activity risk, travel and access.
- **Business / logistics / facility manager**: disruption alerts on corridors and sites.
- **Community member / chief / volunteer**: flood preparedness, emergency contacts, submitting observations.
- **County / NGO operator (desktop)**: monitors source health, reviews community observations, audits what was sent to whom.

Core promise: *every risk shown says who issued it, when, for where, until when, and how sure they are — and a model forecast is never dressed up as an official warning.*

## 2. Research confirmation
Method: pages fetched this session with the WebFetch tool (and, for the KMD PDF, text extracted locally with `pdftotext` because the fetch summariser could not read the PDF). Only what was read is cited. Anything not read is labelled **unverified**.

### 2.1 WMO — Global Status of Multi-Hazard Early Warning Systems 2025 (spec URL)
Read: page loads. Published **12 November 2025**, launched at COP30 (Belém), tracks the UN Early Warnings for All (EW4All) goal of universal coverage by 2027. Page states: **119 countries (60%)** report a multi-hazard early-warning system, "a 113% increase over the past 10 years"; **small island developing States 43%**; comprehensiveness scores up on average 45%; **Africa** comprehensiveness up **72% since 2015**, "the greatest progress of any region, but it still has the lowest scores"; emerging hazards named: extreme heat, wildfires, glacial lake outburst floods. Recommends targeted financing, risk governance, co-development with local communities.
**Mismatch with the spec:** the spec says the report "shows coverage gaps esp. Africa". The page supports *"Africa has the lowest comprehensiveness scores despite the fastest improvement"*; it gives **no Africa-specific coverage percentage**, and no LDC figures (only a link to a 2024 edition). ClimatePulse copy must say "lowest scores", not quote an invented Africa gap. The full report PDF was not read.

### 2.2 Kenya — State of the Climate in Kenya 2025 (spec URL)
Read: PDF is live (6.7 MB), titled *State of the Climate in Kenya 2025*, "Cite as: KMD 2026", described as the 7th instalment. Read via local text extraction:
- Key messages: Kenya's average temperature "risen by about 0.88°C since 1960"; rainfall "increasingly unpredictable"; heatwaves, floods, strong winds and localised cold observed in 2025.
- §4.1: in 2025 "a total of 12 advisories/warnings were issued covering heavy rainfall, strong winds, and high waves" (text: 5 heavy-rainfall, 5 strong-winds, 2 large-waves). *Minor inconsistency inside the report:* body text cites "figure 24/25" for heavy rainfall/strong winds, while the captions are numbered 23/24/25.
- §6.1/6.2: KMD operationalised a **National Framework for Climate Services (2024)**; works with partners on **impact-based forecasts** (Nairobi informal settlements pilot); data requests via the **eCitizen portal (kmd.ecitizen.go.ke)**; **KMD Maprooms** give climate information down to county, sub-county, ward or grid point; data gaps are filled with bias-corrected satellite/reanalysis proxies; not all records are digitised.
- **§6.4 Early Warnings for All is documented:** Kenya is a priority country; **national EW4All launched May 2025**; four pillars with lead agencies named (Pillar 1 risk knowledge UNDRR/NDOC; Pillar 2 observations & forecasting KMD; Pillar 3 dissemination ITU/Communications Authority; Pillar 4 preparedness & response IFRC/Kenya Red Cross).
- **Copyright note (matters commercially):** "may be reproduced for educational or non-profit services without special permission, provided users fully acknowledge the source. All other permission requests … Director, KMD (director@meteo.go.ke)". A commercial product that reproduces report content needs written permission.
The spec's claim "documents Early Warnings for All" is **supported**.

### 2.3 Data sources and terms (what is truly accessible)
| Source | What was read | Usable for ClimatePulse |
|---|---|---|
| **KMD website (meteo.go.ke)** | Home page lists daily/5-day/7-day forecasts, county forecasts, a **CAP alerts** section, monthly/seasonal outlooks, agromet (dekadal/monthly), hydromet flood bulletin, biomet bulletin, Maproom/Mapviewer, data requests. **No data policy, terms of use or API documentation was found; no mobile app listed on the page.** `/alerts` returned 404. | Link-out and attribution always. Redistribution terms **unknown** — ask KMD in writing. Never scrape restricted/paid climate data; data requests go through eCitizen. |
| **KMD CAP feed** `meteo.go.ke/api/cap/rss.xml` | RSS 2.0, "Latest alerts from Kenya Meteorological Department", **5 items**, per-item link to a CAP 1.2 XML file, channel `copyright` field reads "public domain". Newest item at fetch time: 24 Oct 2026. A sample CAP file has identifier, sender, sent (+03:00), status Actual, msgType Alert, scope Public, category Met, event, urgency, severity, certainty, onset/expires, headline, description, instruction, web, contact, areaDesc and a **polygon**. | Best candidate **official input**. Caveats: the "public domain" string is feed metadata, not a licence document — get KMD confirmation; only 5 items are exposed so ClimatePulse must archive what it ingests; the WMO register search snippet suggested a *different* feed URL (S3) — **unverified which is canonical**; areaDesc is free text so geo-matching to counties needs a gazetteer. |
| **WMO Register of Alerting Authorities** | Search result only: Kenya entry "Kenya Meteorological Service", category Geo-Met. | Allow-list of issuing authorities for validation. Page itself not read. |
| **Open-Meteo** | Terms page read: free API is **non-commercial only** (<10,000 calls/day, 5,000/h, 600/min per IP); sites/apps **with subscriptions or ads are not allowed** on the free tier; commercial use needs a **paid plan** (Standard 1M calls/mo, Professional 5M, Enterprise 50M+); data under **CC BY 4.0**; "as is", no warranty, no safety-critical clause. Licence page returned empty → attribution wording and upstream model licences **not read**. | Model forecast + historical reanalysis adapter. **ClimatePulse's agri subscriptions are commercial → paid plan or self-hosting required**; free tier OK only for a non-profit design pilot. Always labelled forecast guidance. |
| **ECMWF open data** | Page read: **CC-BY-4.0 + ECMWF terms, commercial use and redistribution allowed with attribution**; IFS 0.25° (0.1° from 20 Oct 2026), AIFS 0.25°, four runs/day, rolling ~12-run archive only, history needs a Service Agreement, mirrored on AWS/Azure/GCP, portal connection limits, "may be subject to Service Charges". | Heavy (GRIB2): realistic only as a Phase-B+ self-hosted pipeline or via a processed provider. |
| **NASA POWER** | API docs page read: Temporal / Application / Validate / System APIs, HTTP 429 exists. **Spatial resolution, data policy, attribution, rate limits were not on the pages fetched** (404 on the intro page). | Historical agro-climate baselines (candidate). Terms **unverified** — read the data policy before building. |
| **CHIRPS (UCSB CHC)** | Page read: **0.05°**, 50°S–50°N, **1981–near-present**, daily and pentad, **public domain** (CC0-style waiver). **v3 is available and v2 production ends after December 2026.** Latency not stated. | Best fit for rainfall history/anomalies; adapter must target **CHIRPS v3**. |
| **ICPAC / IGAD** | Home page lists seasonal forecast sign-up, EA Hazards Watch, EA Drought Watch, Disaster Risk Management; **no GHACOF mention, no data policy or terms found**. | Link-out and attribution; any redistribution needs ICPAC permission. GHACOF content itself **not verified** here. |
| **FEWS NET** | Home page lists monthly reports, alerts, agroclimatology data, acute food insecurity classification, data explorer; "Data Attribution" policy linked but not read; states it is not official US Government information. | Drought/food-security context; read attribution policy before use. |
| **GDACS** | Home page: UN/EC cooperation framework; hazards earthquakes, cyclones, floods, volcanoes, droughts, forest fires; **RSS, KML and CAP feeds**; terms page not read; footer disclaims liability. | Regional/global context alerts. Not a Kenya official warning source. |
| **ReliefWeb API** | Docs read: **pre-approved `appname` required**; content "may be owned by their original sources"; rate limits not read. | Reported impacts for history (credit original source). |
| **Copernicus / ERA5** | **Not fetched.** | Unverified; candidate reanalysis for history, check CDS licence. |

### 2.4 Standard alert format
**Common Alerting Protocol (CAP) v1.2**, OASIS standard of 1 July 2010 (also ITU X.1303 per WMO guidance in search results), with the WMO Register of Alerting Authorities for validating senders. ClimatePulse ingests CAP, stores the original XML, and derives its own display fields; it never edits an official message's meaning.

### 2.5 Peer / competitor scan (only what could be verified)
| Peer | Verified | Not verified |
|---|---|---|
| Kenya Met (KMD) | Web CAP alerts + county forecast bulletins (pages/feeds above). A 2024 news item (search snippet only) reports a KMD mobile app for near-real-time storm alerts. | App features, store listing, whether still maintained. |
| FASTA | Search snippet: app developed with KMD and University of Leeds, launched 2022; not a KMD product. | Anything else. |
| Ignitia | Home page: AI forecasting, WhatsApp chatbot for hyperlocal rainfall alerts, climate-risk dashboard for insurance/finance, APIs/SMS/radio; "15+ countries" (unnamed); **Kenya not listed**. | Accuracy claims, pricing. |
| Google Flood Hub | Page carries only a disclaimer ("approximate … informational purposes only", check official sources). | Coverage including Kenya, features. |
| Digital Earth Africa | Continent-wide open-data services (water observations, NDVI, crop extent); licence not named on page. | Kenya specifics, licence. |
| WeatherNext-style AI models, Climate Hazards products | Not verified beyond CHIRPS above. | – |

**Differentiation (hypothesis to validate in a pilot, not a verified market gap):** (1) *official warning vs model guidance* separated in layout, wording and alert channels; (2) location → **sector action** rather than raw numbers; (3) **provenance on every card** (source, published, valid, coverage, uncertainty); (4) stale-data honesty; (5) low-bandwidth, Kiswahili-ready, colour-independent risk coding; (6) operator console showing exactly what was ingested, rejected and sent.

### 2.6 Legal and policy notes (to confirm with counsel; none is a compliance claim)
- **Official-warning attribution:** show issuing authority, publication time and a link to the original on every official item; never rewrite severity; "translations/summaries are ClimatePulse's, the original governs".
- **Liability disclaimer:** informational support only; follow KMD / NDOC / county instructions; no guarantee of delivery or timeliness (SMS and email can fail). Provider terms read above disclaim warranties; ClimatePulse must not promise more than its inputs.
- **No unverified AI/model output as official:** enforced in data model (`class = official | guidance | observation | community`) and UI.
- **Kenya Data Protection Act 2019** (not read from the statute; secondary results only): a Parliament-hosted popular guide lists location data as personal data; registration provisions at ss.18–21 and 2021 Registration Regulations; a secondary summary mentions an exemption threshold (turnover < KES 5m and < 10 employees) and conflicting certificate-validity statements. Subscriptions (phone, email, location) make ClimatePulse a controller; design applies **data minimisation (subcounty precision by default, no continuous GPS), explicit consent, easy unsubscribe/delete, retention limits**. Confirm registration/lawful basis/cross-border hosting with counsel.
- **Community observations** are user-submitted, labelled "unverified community observation", moderated, and never trigger official-style alerts.
- **Boundaries/maps:** county/subcounty boundary data licence not verified; prototype uses a **schematic** outline only.

## 3. Problem, goals, non-goals
Goals: location-first risk in one glance; provenance on every risk; sector-specific actions; reliable alert history/delivery status; reproducible historical comparison.
Non-goals (MVP): issuing warnings; replacing KMD; proprietary "AI forecasts" presented as warnings; scraping restricted data; real SMS/email to real people (sandbox adapters only); hardware sensors.

## 4. Success metrics (Phase B / pilot; not measurable now)
Provenance fields present on 100% of displayed risks; zero model-derived items sent through the *official warning* channel; ingestion-to-display latency measured against KMD publish time; delivery-status coverage; pilot-measured comprehension of risk cards. Any behaviour-change or loss-reduction claim only from a real pilot.

## 5. Commercial hypothesis (from the spec; pricing undecided)
Agri subscriptions; enterprise weather intelligence; insurer analytics; NGO/county deployments; weather APIs where licensing permits. **Licensing reality:** the free Open-Meteo tier forbids subscription apps, KMD redistribution terms are unknown, and KMD report content needs permission for commercial reuse — so revenue products depend on paid provider plans and written agreements, not on free feeds.

## 6. Design identity
**Chart-room, not dashboard:** survey-chart paper (cool grey-blue), deep ocean-ink navy, **isobar contour lines** as the brand motif, a pulse-line mark on a map pin. Four-level **warning ladder with shape + label + hatch density** (circle / triangle / diamond / octagon) so colour is never the only signal. Three provenance "voices": **official = solid, filled seal header**; **forecast guidance = dashed outline, no fill, "not an official warning"**; **community = dotted outline, "unverified"**. Distinct from the siblings (BizLedger ledger-paper, TenderLens procurement dashboard).
