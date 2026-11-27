# User guide

**Public pages (no account):**
* **Map**: choose a county (and subcounty where available) with the search box, the selects, or the map. Time window and hazard chips filter. "Lite mode" removes the map and shows a table. Right panel: highest official warning, **Official warnings** (solid dark header, filled level shape), **Forecast guidance** (dashed outline, hollow shape, always "not an official warning"), conditions and 7-day table, **community observations** (dotted, "unverified"), data gaps.
* How to read a card: who issued it, when, where, until when, how sure, what to do. Level is shape + number + word, never colour alone. "Last known" means the source has not refreshed in time: check the issuer.
* **Sectors**: farmer, school (outdoor verdict from official warnings only), business, community.
* **Alerts**: add a subscription (county/subcounty, hazards, minimum level, email or sandbox SMS, quiet hours, opt-in guidance digest, consent). You receive a private management link: bookmark it to see delivery status, export or delete your data.
* **History**: rainfall this season vs average with checksum and CSV export (synthetic dataset).
* **Prepare**: draft guidance and unverified contacts, flagged as such.
* **Community**: report what you see (10-280 chars, no phone numbers; photo needs sign-in; EXIF removed). It stays unverified.
* **Offline**: a service worker keeps the last-viewed pages; a banner shows the saved time.

**Operators (TOTP required):** `/ops`: source health, ingest CAP (paste/upload/fixture, shows the eight checks), alert pipeline log, deliveries with retry, moderation queue (own counties), audit log, API keys. **Admins** also: source configuration (enable, stale threshold, sender allow-list), guidance/contact review (named reviewer + citation required), users.
