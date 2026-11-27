# ClimatePulse

Location-based weather risk decision support for Kenya. **Official warnings** (validated CAP only) are solid and filled; **forecast guidance** is dashed, hollow and always labelled "not an official warning"; **community observations** are dotted and "unverified". Complements, never replaces, KMD / NDOC / county authorities. MVP on **synthetic demonstration data**; **not production ready**.

## Run
```
uv sync
uv run climatepulse init-db
uv run climatepulse seed-demo          # writes ./.demo-credentials (git-ignored)
uv run climatepulse serve --port 4381  # http://127.0.0.1:4381
```
Tests: `uv run pytest --cov` · e2e: `uv run pytest tests/e2e -m e2e` (starts its own server on port 4381; uses a locally installed Chromium) · lint/types/security: `uv run ruff check src tests && uv run mypy src && uv run bandit -q -r src && uv run pip-audit`.

Docs in `docs/` (ARCHITECTURE, DATA-SOURCES, DECISIONS, SECURITY, API, DEPLOYMENT, PILOT, USER-GUIDE, KNOWN-LIMITATIONS, COVERAGE, DESIGN-FIDELITY, ACCEPTANCE-REPORT). Design package in `design/`. Environment variables: `.env.example`.
