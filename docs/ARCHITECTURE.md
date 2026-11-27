# Architecture

Modular monolith: Python 3.12 (uv) · FastAPI · SQLAlchemy 2 · Alembic · Jinja2 server-rendered pages · ~150 lines of vanilla JS (no CDN, no framework) · SQLite for dev/test, Postgres-portable schema (JSON, String, Integer, Float, tz-aware DateTime; CHECK constraints written portably). Postgres has **not** been run here.

```
CLI (init-db, seed-demo, evaluate-alerts, fetch-cap, fetch-forecast, create-admin, serve)
web/  pages (map, sector, history, prepare, community, sources) | alerts_routes | account | ops | api (/api/v1)
domain.py  source_class, voice_for(), levels, hazards     ingest.py  CAP pipeline -> official Risk
sources/   cap.py forecast.py rainfall.py registry.py      alerts.py  engine, quiet hours, idempotent deliveries, retries
stale.py   history.py  geo.py  uploads.py  audit.py  crypto.py  notify.py (sandbox mailer/SMS)  fetcher.py
models.py  (SQLAlchemy)  ->  SQLite | Postgres
```

## The provenance rule (central design constraint)
`Voice.OFFICIAL` is produced by exactly one function, `domain.voice_for(source_class, has_accepted_cap, source_is_official)`. Enforcement layers:
1. DB CHECK: `official_warning` risks need `message_id`; guidance level <= 3; official alerts need a risk.
2. ORM `before_insert` on `Risk`: an official risk must point to an **accepted** CAP message whose source is official-class; non-official risks cannot sit on official sources.
3. ORM `before_insert` on `Alert`: an alert labelled `official` must wrap an official risk; a `guidance_notice` cannot wrap an official risk.
4. Engine re-checks `risk.is_official` before generating.
5. Templates/API read `risk.voice` only (`data-voice`, `not_an_official_warning` flag).
Tests: `tests/test_source_class.py` (full voice matrix, every insert path, UI and API labelling).

## Alert engine (`alerts.py`)
`evaluate()` = generate official alerts from risks in `alert_state=pending` that are official, accepted, unexpired, uncancelled, unsuperseded and from a **non-stale enabled source** -> opt-in guidance digest (class `guidance_notice`, never official) -> dispatch. Deliveries: unique `idempotency_key = sha256(subscription|alert|channel)`; SMS quiet hours (L3-4 official bypass; held until quiet end); failures retry at +5 min, +30 min, then stop (3 attempts); bounces are terminal but operator-retryable; a `sent` delivery is never re-sent. Statuses: queued, sent (sandbox, not confirmed), delivered (reserved for real providers), failed, bounced, held, suppressed.

## Historical intelligence (`history.py`)
Season-to-date vs baseline (mean of other complete years, P10-P90 band, or a chosen year). `checksum = sha256(canonical JSON{method_version, params, series, baseline, p10, p90})`, `inputs_hash` over the rows read; each new checksum is stored in `history_computations`.

## Low-bandwidth / offline
Server-rendered HTML + 3 CSS files + 1 JS file; no web fonts. `static/sw.js`: app shell cache; network-first navigation with cached copy fallback, flagged `data-offline=1` so the page shows the "You are offline... last saved copy from <time>" banner. Private paths (/ops, /account, /login, /alerts/manage, /api, /media) are never cached. Lite mode (cookie) drops the map.

## Deviations from the recommendation (see DECISIONS.md)
No Leaflet (D9), no APScheduler (D10). Everything else follows the recommended stack.

## Scheduler
`climatepulse evaluate-alerts` every minute via cron/systemd/compose loop; also runs synchronously after each operator ingest.
