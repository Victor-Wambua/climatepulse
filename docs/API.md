# API

OpenAPI 3: `GET /api/openapi.json`, Swagger UI at `/api/docs` (generated from the code; always current).

Auth: public read endpoints are rate-limited (120/min/IP). Notification endpoints need `Authorization: Bearer cpk_...` or `X-API-Key`. Keys are created by operators/admins at `/ops/keys` with scopes `notifications:write` and/or `alerts:read`, shown once, revocable.

| Method & path | Auth | Purpose |
|---|---|---|
| `GET /api/v1/places?q=` | public | search counties/subcounties (max 8) |
| `GET /api/v1/places/{id}/risks?window=now\|24\|72\|168&layer=` | public | active risks, each with `source_class`, `voice`, `label`, issuer, published/valid, coverage, certainty/uncertainty, `stale`, `data_class`, `synthetic`, `not_an_official_warning` |
| `GET /api/v1/places/{id}/conditions` | public | latest forecast snapshot with model run, retrieval time, staleness |
| `GET /api/v1/sources` | public | catalogue with terms status and health |
| `GET /api/v1/history?place=&season=&year=&compare=` | public | reproducible comparison with `inputs_hash` and `checksum` |
| `POST /api/v1/subscriptions` | key `notifications:write` | create (requires `consent_obtained: true`); queues a sandbox test message |
| `GET/DELETE /api/v1/subscriptions/{id}` | key | read / delete |
| `GET /api/v1/alerts?place_id=&limit=` | key `alerts:read` | alert history (class, level, subject) |
| `GET /api/v1/alerts/{id}/deliveries` | key `alerts:read` | per-channel status, attempts, reason (no recipient data) |
| `POST /api/v1/alerts/{id}/retry` | key `notifications:write` | retry failed/bounced deliveries (never re-sends `sent`) |

Errors are `{"detail": ...}` with 401/403/404/422/429. Browser form endpoints (HTML) are not part of the API contract.
