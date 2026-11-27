# Security

Not production-ready. Checks below were executed; risks listed honestly. No compliance claim is made (Kenya Data Protection Act 2019 considerations are listed, not asserted).

## Controls implemented (with tests)
| Area | Control | Test |
|---|---|---|
| AuthN | scrypt password hashes (N=2^14), 12+ char policy, constant-time compare, dummy hash for unknown users, lockout 5 fails/15 min, IP + per-account rate limits, session cleared on login (fixation) | `test_security.py` |
| MFA | TOTP (RFC 6238, verified against RFC vectors) mandatory for operator/admin; enrolment at first sign-in; password-only session cannot reach /ops | `test_privileged_password_alone...`, `test_mfa_enrolment...` |
| AuthZ | Roles user/observer/operator/admin; staff pages need operator+, config/users/content need admin; operators moderate only their org's counties; admins cannot change their own role | `test_authz_matrix`, `test_moderation_flow_and_scope` |
| Sessions | signed HttpOnly SameSite=Lax cookie; privileged idle timeout 30 min; Secure flag via `CP_COOKIE_SECURE` | `test_idle_timeout...` |
| CSRF | synchroniser token in session on every browser POST (403 otherwise); API uses keys, no cookies | `test_csrf_required_on_all_browser_posts` |
| XSS | Jinja autoescape everywhere, strict CSP (`script-src 'self'`, no inline scripts/handlers; `style-src` allows inline styles for SVG/layout), `nosniff`, `X-Frame-Options: DENY` | `test_observation_submit...escaped`, `test_no_inline_event_handlers...` |
| SQLi | SQLAlchemy parameterised queries only | review + bandit |
| Uploads | JPEG/PNG magic bytes, 2 MB, pixel-bomb limit, decode + **re-encode to JPEG (EXIF/GPS and appended payloads dropped)**, random filenames outside static, photos public only after moderator review, login required for photos | `test_upload_abuse_*`, `test_photo_requires_login_and_is_sanitised` |
| XML | defusedxml (XXE, entity bombs), 256 KB cap | `test_xml_entity_attacks_blocked` |
| API keys | `cpk_<prefix>_<secret>`; only a keyed HMAC stored; scopes; revocable; shown once | `test_api_key_scopes` |
| Data at rest | phone numbers and TOTP secrets encrypted (Fernet) | `test_phone_is_encrypted_at_rest` |
| Audit | append-only table with hash chain (tamper-evident, verified on /ops/audit) | `test_audit_chain_tamper_evident` |
| Privacy | subscriber export + hard delete via private link; minimal data; location search by name; geolocation once, rounded, not stored | `test_subscription_flow...` |
| Secrets | env only; staging refuses the default secret; `.env.example` has placeholders | `test_staging_refuses_default_secret` |
| Network | live fetching off by default; tests block sockets | `test_fetcher.py` |

## Scans run (final)
`ruff check`: clean. `mypy src`: clean (39 files). `bandit -r src`: 0 findings (two annotated `nosec`: seeded RNG for synthetic data; Element import used for typing only). `pip-audit`: no known vulnerabilities in dependencies (the local project itself is skipped as not on PyPI).

## Known risks / not done
* Rate limiter and lockout counters are in-process (single worker); use a shared store for multi-worker staging.
* Email/SMS are sandbox: no SPF/DKIM, no bounce webhooks, no real unsubscribe-by-reply.
* No CAPTCHA on anonymous observation/subscription forms (rate limit only).
* Account registration reveals "could not register" for duplicate emails (mild enumeration at best); no email verification, no password reset flow.
* Moderation does not scan text for abuse beyond a 9+ digit PII guard.
* No WAF, TLS termination or HSTS preload (HSTS header sent when `CP_COOKIE_SECURE=true`); no dependency pinning policy beyond `uv.lock`.
* Penetration test and independent review not done. Screen reader testing not done.
* Kenya DPA 2019: lawful basis, registration, cross-border hosting and retention schedule need counsel. No retention job exists.
