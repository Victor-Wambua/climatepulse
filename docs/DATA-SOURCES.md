# Data sources, licence status and adapters

Every source row carries: `source_class`, `terms_status`, `terms_note`, `attribution`, `cadence`, `max_age_minutes` (stale threshold), `enabled`, `live_fetch_enabled`, `last_attempt_at`, `last_success_at`, `last_error`. Every ingested message carries `retrieved_at`, `checksum`, raw XML and validation checks; every risk carries `published_at`, `valid_from/to`, `data_class`. Visible at `/sources` and `GET /api/v1/sources`.

| Source id | Class | Adapter | Default | Terms status | Notes / outstanding |
|---|---|---|---|---|---|
| `synthetic-cap` | official_warning (synthetic) | CAP 1.2 | ON | synthetic | Fictional issuer `example-issuer@climatepulse.invalid`. Labelled synthetic everywhere. |
| `kmd-cap` | official_warning | CAP 1.2 / RSS | **OFF** | **unconfirmed** | `copyright: "public domain"` in feed metadata only; no terms page. **Written KMD confirmation OUTSTANDING (not contacted).** Allow-list empty. Feed exposes 5 items, so ClimatePulse archives what it ingests. Two candidate feed URLs were seen in research: canonical one unverified. |
| `synthetic-forecast` | forecast_guidance | Open-Meteo-shaped JSON | ON | synthetic | |
| `open-meteo` | forecast_guidance | Open-Meteo JSON | **OFF** | non_commercial_only | Free tier non-commercial; paid plan needed (cost approval, not purchased). CC BY 4.0 attribution text stored. |
| `synthetic-rainfall` | forecast_guidance (history) | CHIRPS-style CSV | ON | synthetic | Seeded generator, NOT CHIRPS. |
| `chirps` | forecast_guidance (history) | CSV place summaries | **OFF** | public_domain | Target v3. GeoTIFF unsupported. |
| `community` | community_observation | web form | ON | n/a | Unverified until moderated; never official. |

## Adapter interface (one shape, three kinds)
* **CAP** (`sources/cap.py`, `ingest.py`): full CAP 1.2: identifier/sender/sent/status/msgType/scope/source/restriction/addresses/code/note/references/incidents; multiple `info` (language, category, event, responseType, urgency, severity, certainty, audience, eventCode, effective/onset/expires, senderName, headline, description, instruction, web, contact, parameter, resource); multiple `area` (areaDesc, polygon, circle, geocode, altitude, ceiling). XML via defusedxml. Eight pipeline checks (well-formed CAP 1.2, official source, sender allow-list, Actual+Public+supported msgType, not expired/future, not duplicate, severity+hazard recognised, area resolves). Update supersedes and Cancel cancels referenced messages. Sender attribution (issuer = `senderName` else `sender`).
* **Forecast** (`sources/forecast.py`): Open-Meteo JSON -> `ForecastSnapshot` -> transparent threshold rules (`thresholds-v1`: rain 20/40/80 mm/day, heat 35/38/41 C, gusts 50/65/80 km/h -> indicative L1-3) -> `forecast_guidance` risks only.
* **Rainfall** (`sources/rainfall.py`): CSV `place_id,year,dekad,rain_mm` -> `historical_rainfall`.

## Live fetching (CLI only, never in tests, never in the web app)
`climatepulse fetch-cap [--source kmd-cap] [--ack-unconfirmed-terms]` and `climatepulse fetch-forecast --place <id>`. Guards in order: `CP_LIVE_FETCH=1` -> source `enabled` + `live_fetch_enabled` -> terms acknowledgement (unconfirmed / non-commercial) -> minimum interval per source (rate limit, default 600 s; 3600 s Open-Meteo) -> robots.txt (fail closed) -> conditional ETag request -> sequential fetch with 1 s spacing, max 5 CAP items, 2 MB body cap, no redirects followed. **No live fetch was executed during the build**; tests use a fake HTTP client and sockets are blocked.

## Staleness
`stale.source_health()`: `ok | stale | failing | never | disabled` from `last_success_at` and `max_age_minutes` (configurable per source in the admin UI). Stale items show "last known", a hatched card, a map badge and a banner; **no new official alerts are generated from a stale source** (they wait until the source is healthy again).
