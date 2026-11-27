# Decisions log

| # | Decision | Why | Status |
|---|---|---|---|
| D1 | **Synthetic fixtures are the default dataset**, labelled "Synthetic demonstration data" in the UI (bar on every page, chip on every card, `data_class` on every record). | Nothing live is verified/licensed; the brief forbids faking integrations. | Done |
| D2 | **KMD CAP feed is an adapter, OFF by default**, allow-list of senders EMPTY. | The feed's `copyright` field says "public domain" but no KMD terms page exists: redistribution/commercial use is UNCONFIRMED. Written KMD confirmation is an **outstanding external dependency** (not contacted). With an empty allow-list every live message is rejected until real sender identifiers are confirmed. | Outstanding |
| D3 | **Open-Meteo adapter present, OFF**; terms_status `non_commercial_only`. Live fetch refuses unless `CP_OPENMETEO_NONCOMMERCIAL_ACK=1`. | Free tier is non-commercial only (no subscription apps). A paid plan is a **cost-approval item: not purchased**. | Outstanding |
| D4 | **CHIRPS target is v3** (v2 production ends Dec 2026). CSV place-summary adapter only; GeoTIFF reading NOT implemented. | Public domain (per design research) but raster libraries are impractical here; a summary CSV step would run outside the app. | Partial |
| D5 | ECMWF open data (CC-BY) noted as a future self-hosted pipeline; no code. | GRIB2 heavy. | Deferred |
| D6 | **`source_class` enum** (`official_warning | forecast_guidance | community_observation`) enforced at four layers: `voice_for()`, DB CHECK constraints, ORM `before_insert` guards on `Risk` and `Alert`, and alert-engine defence-in-depth. | "No model/AI output may ever be an official warning." | Done + tested |
| D7 | CAP severity -> level: Minor 1, Moderate 2, Severe 3, Extreme 4; Unknown severity is REJECTED. Guidance levels capped at 3. | Design IA rule; unknown cannot be levelled honestly. | Done; confirm with KMD |
| D8 | Official area matching uses **county reference points** (polygon/circle/geocode/areaDesc), not boundaries. | No licensed boundary dataset verified. Disclosed on every official card. | Outstanding: boundary data |
| D9 | Map: schematic SVG only. **Leaflet is NOT vendored**; no tile provider code is shipped. | Boundary/tile licensing unverified; the schematic map is the design's fallback and is the only map. | Deviation, documented |
| D10 | Alert scheduling is a **CLI command** (`evaluate-alerts`, cron/systemd/compose loop), not APScheduler. | Simpler, testable, single code path (also run after each operator ingest). | Done |
| D11 | Sessions via signed cookie; privileged users need TOTP; in-process rate limiter (single worker). | Keeps the monolith simple; limitation documented. | Done |
| D12 | Stack: Python 3.12/uv, FastAPI, SQLAlchemy 2, Alembic, Jinja2, vanilla JS. No deviation from recommendation except D9/D10. | | Done |
| D13 | Emergency numbers are NOT seeded. Contacts are "unverified" until an admin records a named official source. Guidance entries are all DRAFT until a named reviewer + citation are recorded. | Never invent official data. | Done |
| D14 | SMS = adapter interface + sandbox; email = logged sandbox mailer. Sandbox "sent" is never shown as "delivered". | No provider contract. | Outstanding |
