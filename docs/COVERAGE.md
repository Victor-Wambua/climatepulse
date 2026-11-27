# Coverage definition and results

Run: `uv run pytest --cov` (unit/integration, e2e excluded) — **158 passed**; overall **90.6 %** (3,352 statements, branch coverage on). E2E (`uv run pytest tests/e2e -m e2e`): **5 passed**.

## Critical modules (business rules and safety)
| Module | Why critical | Coverage |
|---|---|---|
| `alerts.py` | generation rules, idempotency, quiet hours, retries | 95.5 % |
| `sources/cap.py` | CAP 1.2 parsing | 92.6 % |
| `ingest.py` | validation pipeline, official-risk creation | 94.9 % |
| `stale.py` | stale detection | 95.0 % |
| `domain.py` + `models.py` | `source_class` / `voice_for` / DB guards | 100 % / 98.4 % |
| `history.py` | reproducible computations | 97.2 % |
| `uploads.py` | upload hardening | 92.1 % |
| `crypto.py` | passwords, TOTP, field encryption | 92.0 % |
| `fetcher.py` | live-fetch guards | 81.4 % (real HTTP client line untested by design) |
| **Statement-weighted, alerts+cap+ingest+stale+domain+models+history+uploads** | | **97.0 %** (1,112 of 1,146 lines) |

Lower: `web/api.py` 75.6 %, `web/pages.py` 82.6 %, `web/ops.py` 84.5 %, `web/factory.py` 0 % (entry point, exercised by e2e only), `clock.py` 78 % (FakeClock helpers).
Coverage is a floor, not proof of correctness: no user testing, no load testing.
