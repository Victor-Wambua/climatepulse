# Acceptance report: ClimatePulse (Phase B)

Status: **MVP on synthetic data; not production ready.** Legend: Met / Partial / Not met. Evidence = test names, files or commands executed in this build.

Executed results: `uv run pytest --cov` -> **158 passed**, overall coverage **90.6 %**, critical modules **97.0 %** (docs/COVERAGE.md). Playwright e2e **5 passed**, 0 browser console errors. `ruff` clean, `mypy` clean (39 files), `bandit` 0 findings, `pip-audit` no known vulnerabilities. Docker/Postgres/CI **not run** (no Docker/Postgres locally; CI workflow not pushed).

## A. Spec "Acceptable when"
| Criterion | Status | Evidence |
|---|---|---|
| Official-source data shown with attribution | **Met** (on synthetic issuer) | card shows issuer, source name, attribution, original CAP view; `test_synthetic_label_and_provenance_fields_on_every_official_card`. Real KMD attribution wording depends on KMD terms (outstanding). |
| Forecast timestamps visible | Met | model run + retrieval time on conditions; published/valid on cards |
| Stale data identified | Met | `test_stale.py` (fake clock), `test_ui_shows_stale_banner`, e2e stale banner |
| Alerts only from valid inputs | Met | ingest 8 checks (`test_ingest.py`), engine skips stale/expired/superseded, `test_alerts_not_generated_from_stale_source_then_resume` |
| Location subscriptions | Met | web + API; `test_subscription_flow_manage_export_delete`, matching tests |
| Notifications logged | Met (sandbox) | `deliveries`, `delivery_attempts`, `sandbox_messages`, history pages, audit log |
| Risk explanations understandable | **Partial** | "What this means / what to do" on every card; **no comprehension testing** |
| Data gaps disclosed | Met | per-place gaps section, sources page, empty-state copy |
| Historical comparisons reproducible | Met | `test_comparison_is_reproducible`, checksum/inputs hash/method version (synthetic dataset) |
| No unverified AI forecast as official warning | **Met** | `source_class` + DB/ORM/engine guards; `test_source_class.py` (matrix, inserts, UI, API) |

## B. Functional areas A-H
| Area | Status | Notes |
|---|---|---|
| A Location weather | **Partial** | county + subcounty (6 demo counties, synthetic), search, current + 7-day forecast with source/time/validity, history; live providers off; no licensed boundaries |
| B Hazard monitoring (6 hazards) | Met | all six hazards modelled in CAP classification, thresholds, layers; only from valid inputs |
| C Risk dashboard | Met | category, source, published, valid, coverage, uncertainty, precautions from library with citation/reviewer/date (all seed entries DRAFT and marked so), stale marking |
| D Sector views | **Partial** | four views built; farmer planting/harvest guidance absent (needs approved sources); business "add a site" absent |
| E Alert engine | Met (sandbox) | subscriptions, categories, email sandbox, SMS adapter (sandbox, outstanding), history with status, retries, idempotency, quiet hours; no real providers |
| F Data integration | **Partial** | adapters + guards built; no live source verified or running; KMD/Open-Meteo terms outstanding; GeoTIFF unsupported |
| G Historical intelligence | Met (synthetic data) | observations vs reported impacts; reproducible; CSV export |
| H Preparedness + contacts | **Partial** | pages, review workflow, citation/reviewer enforcement (DB CHECK); content is draft/unverified: no official numbers or reviewed text exist yet |
| Community observation + photo + moderation | Met | validation, EXIF stripped, unverified label, scoped moderation, audit |
| Low-bandwidth, offline, stale banner | Met | server-rendered, small payloads, real service worker, e2e offline test (payload size not formally measured) |

## C. Brief-specific items
| Item | Status | Evidence / note |
|---|---|---|
| Visual rule solid/dashed/dotted; level never by colour alone | Met | e2e computed-style assertions; shared tokens/sprite |
| Provider adapters behind one pattern incl. terms status, attribution, retrieval timestamp, validity, stale, on/off | Met | `models.Source`, `sources/*`, admin config |
| Live fetch only via CLI, robots/terms, cache (ETag), rate-limit, off by default, never in tests | Met | `fetcher.py`, `test_fetcher.py`; **not executed live** |
| Synthetic default dataset labelled | Met | banner + chips |
| Leaflet vendored, tiles off by default | **Not met** | schematic SVG only (D9) |
| Auth roles + TOTP + RBAC + rate limit + CSRF + audit + API keys | Met | `test_security.py` (authz matrix, CSRF on all POSTs, lockout, MFA) |
| Sandbox mailer; SMS interface | Met | outstanding real providers |
| APScheduler/cron job | Met via CLI/cron | D10 |
| Postgres-portable + compose labelled not run | Met (portable by construction; **unverified on Postgres**) | migration parity test on SQLite |
| CAP tests from authored spec examples | Met | `test_cap_parser.py` (4 authored examples + 11 invalid variants + XXE) |
| Playwright e2e of the specified journey | Met | `tests/e2e/test_journey.py` |
| Mobile + 320 px checks | Met | e2e on 10 routes, no horizontal scroll, targets >= 24 px |
| Screenshots vs design | Partial | docs/DESIGN-FIDELITY.md (visual comparison, no pixel diff, contrast not re-measured) |
| Docs set, CI file, Dockerfile, health, backup notes | Met | docs/*, `.github/workflows/ci.yml` (not pushed), Dockerfile/compose (not built), `/healthz` |
| Kiswahili | **Not met** | UI strings not implemented |

## D. Universal list
| Item | Status | Evidence |
|---|---|---|
| Critical journeys work | Met (synthetic) | e2e journey passes |
| Data persists | Met | SQLAlchemy + migration; tests reload from DB |
| Business logic tested | Met | 158 tests; critical coverage 97.0 % |
| AuthN + AuthZ | Met | `test_security.py` |
| Critical data protected | Met / Partial | phone + TOTP encrypted; hashed passwords/keys; no key rotation tooling |
| Error handling | Met | validation errors inline, 4xx/429 pages, CAP rejection reasons logged |
| Reports from actual data | Met (synthetic) | ops dashboard KPIs, history, alert history from DB |
| APIs documented | Met | OpenAPI + docs/API.md |
| Tests executed | Met | numbers above |
| No unresolved critical security issue | Met (known risks listed in SECURITY.md; no pen test) |
| Deployable to staging | **Partial** | Dockerfile/compose written, **not built or run**; Postgres unverified |
| Docs complete | Met | README, ARCHITECTURE, DATA-SOURCES, DECISIONS, SECURITY, API, DEPLOYMENT, PILOT, USER-GUIDE, KNOWN-LIMITATIONS, COVERAGE, DESIGN-FIDELITY |
| Known limitations disclosed | Met | KNOWN-LIMITATIONS.md |
| Pilot plan exists | Met | PILOT.md (no pilot run) |
| Business + impact metrics defined | Met | PILOT.md; no figures claimed |

## Outstanding external dependencies
Written KMD confirmation of CAP redistribution/commercial use and real sender ids; Open-Meteo paid plan (cost approval); licensed county/subcounty boundaries; named reviewer for guidance and verified emergency contacts; SMS and email providers; counsel review (liability, Data Protection Act); Kiswahili review; production hosting decisions.
