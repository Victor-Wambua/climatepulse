# Deployment (STAGING ONLY — nothing deployed, Docker not built or run here)

## Local
```
uv sync
cp .env.example .env            # edit; never commit
uv run climatepulse init-db     # alembic upgrade head
uv run climatepulse seed-demo   # synthetic data + demo accounts (credentials written to ./.demo-credentials, git-ignored)
uv run climatepulse serve --port 4381
uv run climatepulse evaluate-alerts   # the scheduled job (run from cron each minute)
```
Admin: `CP_ADMIN_PASSWORD=... uv run climatepulse create-admin you@example.org` (TOTP enrolled at first sign-in).

## Staging template (not executed)
`Dockerfile` (non-root, healthcheck `/healthz`), `docker-compose.yml` (Postgres 16 + app + scheduler loop). Before building: add `psycopg[binary]` to dependencies; set `CP_SECRET_KEY`, `POSTGRES_PASSWORD`, `CP_COOKIE_SECURE=true`; put a TLS-terminating reverse proxy (Caddy/nginx) in front; run one app worker (in-process rate limiter) or add a shared limiter. Postgres compatibility of the migration is **unverified**.
Health: `/healthz` (liveness), `/readyz` (DB check).

## Config
All via env (`.env.example`). Live provider fetching stays off (`CP_LIVE_FETCH`), real mail/SMS providers are not configured (sandbox only). Do not enable live KMD/Open-Meteo use before the terms decisions in DATA-SOURCES.md.

## Backup and recovery notes
* SQLite: `sqlite3 climatepulse.db ".backup backup.db"` nightly + copy `uploads/`; Postgres: `pg_dump -Fc` nightly, test restore monthly.
* What matters most: `ingested_messages` (raw CAP archive; the feed only exposes 5 items), `audit_log`, `subscriptions` (contact data: encrypt backups), `uploads/`.
* Keep `CP_SECRET_KEY`/`CP_FIELD_KEY` backed up separately: without them encrypted phone/TOTP fields and API keys cannot be read.
* Restore: stop app, restore DB + uploads, `climatepulse init-db`, start, check `/readyz` and the audit-chain indicator at `/ops/audit`.
* Retention: no automatic deletion job exists (known limitation); define a schedule with counsel.

## Staging checklist
TLS + HSTS; secrets from a secret manager; `CP_ENV=staging`; synthetic-data banner remains while `is_synthetic` sources are enabled; monitoring on `/healthz` and on "source health" (`/ops`).
