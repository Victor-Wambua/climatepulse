# Known limitations (honest list)

1. **Everything shown is synthetic.** No live integration has been run or verified. KMD terms unconfirmed; Open-Meteo commercial plan not purchased.
2. County matching uses reference points; no licensed boundary data. Subcounty data exists for 6 demo counties and is synthetic.
3. **No Leaflet / tile map** (only the schematic SVG); guidance zones are approximate ellipses over county points.
4. CHIRPS: CSV only; GeoTIFF unsupported; history dataset is a seeded generator.
5. Email/SMS sandbox only; no real provider, bounce webhooks, delivery receipts ("delivered" never occurs).
6. Kiswahili UI strings not implemented (draft level names exist in code only; language is stored on the subscription).
7. Guidance library and emergency contacts are DRAFT/UNVERIFIED until a named authority reviews them; no numbers are seeded.
8. Planting/harvest guidance for farmers is not provided (needs approved sources); the farmer view shows rainfall comparison only.
9. Scheduler is a CLI/cron command; rate limiter/lockout in-process; single worker.
10. No password reset, email verification, retention job, CAPTCHA.
11. Postgres and Docker artefacts were not run. Playwright ran on Chromium only, headless.
12. No screen-reader, colour-blind-user, low-end-device or load testing; no user comprehension testing. Performance targets are unmeasured.
13. CAP Cancel produces no public "cancelled" notice; non-English CAP `info` blocks are parsed but only the English/first block is shown.
14. Not production ready. No regulatory compliance claim (Kenya DPA 2019 review needs counsel).
