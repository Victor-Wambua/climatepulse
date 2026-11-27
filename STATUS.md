# ClimatePulse — STATUS
Phase A (design): complete (`design/`). **Phase B (build): complete for the MVP scope; not production ready.**
- Stack: Python 3.12/uv, FastAPI, SQLAlchemy 2 + Alembic, Jinja2, vanilla JS, SQLite (Postgres-portable, unverified), service worker.
- Run: `uv sync && uv run climatepulse init-db && uv run climatepulse seed-demo && uv run climatepulse serve --port 4381` (ports 4380-4399).
- Quality (executed): 158 tests pass, 90.6 % coverage (critical modules 97.0 %), 5 Playwright e2e pass, ruff/mypy/bandit clean, pip-audit no known vulns.
- Data: synthetic by default and labelled. No live integration run. Live fetch is CLI-only, off by default.
- Outstanding external: KMD written terms + sender ids, Open-Meteo paid plan, licensed boundaries, guidance/contact reviewer, SMS/email providers, counsel review.
- Not done: Leaflet/tile map, Kiswahili UI, farmer planting guidance, Docker/Postgres run, pilot.
- See `docs/ACCEPTANCE-REPORT.md`, `docs/KNOWN-LIMITATIONS.md`. No remote; nothing pushed.
