import pytest
from sqlalchemy import select

from climatepulse.audit import audit, verify_chain
from climatepulse.crypto import totp_now
from climatepulse.domain import Role
from climatepulse.models import ApiKey, AuditLog, User
from climatepulse.web.app import create_app
from conftest import PW, csrf_of, make_user, sign_in

STAFF_GET = ["/ops", "/ops/ingest", "/ops/pipeline", "/ops/deliveries", "/ops/moderation", "/ops/audit", "/ops/keys"]
ADMIN_GET = ["/ops/sources", "/ops/content", "/ops/users"]


@pytest.mark.parametrize("path", STAFF_GET + ADMIN_GET)
def test_anonymous_redirected_to_login(client, path):
    r = client.get(path, follow_redirects=False)
    assert r.status_code == 303 and r.headers["location"].startswith("/login")


def test_authz_matrix(client, seeded, clock, org):
    roles = {"user": Role.USER, "observer": Role.OBSERVER, "operator": Role.OPERATOR, "admin": Role.ADMIN}
    expect = {"user": (403, 403), "observer": (403, 403), "operator": (200, 403), "admin": (200, 200)}
    from fastapi.testclient import TestClient

    for name, role in roles.items():
        make_user(seeded, f"{name}@m.invalid", role, org=org.id if role is Role.OPERATOR else None)
        c = TestClient(client.app)
        sign_in(c, seeded, f"{name}@m.invalid", clock)
        s, a = expect[name]
        assert {c.get(p).status_code for p in STAFF_GET} == {s}, (name, "staff")
        assert {c.get(p).status_code for p in ADMIN_GET} == {a}, (name, "admin")


def test_privileged_password_alone_is_not_enough(client, seeded, clock):
    make_user(seeded, "op@x.invalid", Role.OPERATOR)
    tok = csrf_of(client, "/login")
    r = client.post("/login", data={"email": "op@x.invalid", "password": PW, "csrf_token": tok, "next": "/ops"}, follow_redirects=False)
    assert r.headers["location"].startswith("/login/mfa")
    assert client.get("/ops", follow_redirects=False).status_code == 303  # half-authenticated
    tok = csrf_of(client, "/login/mfa")
    bad = client.post("/login/mfa", data={"code": "000000", "csrf_token": tok})
    assert bad.status_code == 401
    assert client.get("/ops", follow_redirects=False).status_code == 303


def test_mfa_enrolment_on_first_privileged_login(client, seeded, clock):
    make_user(seeded, "newop@x.invalid", Role.OPERATOR, totp=False)
    tok = csrf_of(client, "/login")
    client.post("/login", data={"email": "newop@x.invalid", "password": PW, "csrf_token": tok, "next": "/ops"})
    page = client.get("/login/mfa").text
    import re

    secret = re.search(r'class="mono pre">([A-Z2-7]+)<', page).group(1)
    tok = csrf_of(client, "/login/mfa")
    r = client.post("/login/mfa", data={"code": totp_now(secret, at=clock.now().timestamp()), "csrf_token": tok, "next": "/ops"}, follow_redirects=False)
    assert r.status_code == 303 and client.get("/ops").status_code == 200
    seeded.expire_all()
    u = seeded.scalar(select(User).where(User.email == "newop@x.invalid"))
    assert u.totp_enabled and u.totp_secret == secret
    assert secret not in seeded.connection().exec_driver_sql("select totp_secret from users where email='newop@x.invalid'").scalar()  # encrypted at rest


def test_lockout_after_repeated_failures(client, seeded, clock):
    make_user(seeded, "u@x.invalid", Role.USER)
    for _ in range(5):
        tok = csrf_of(client, "/login")
        assert client.post("/login", data={"email": "u@x.invalid", "password": "wrong-password-1A", "csrf_token": tok}).status_code == 401
    tok = csrf_of(client, "/login")
    r = client.post("/login", data={"email": "u@x.invalid", "password": PW, "csrf_token": tok})
    assert r.status_code == 429 and "Too many failed attempts" in r.text
    clock.advance(minutes=16)
    client.app.state.cp.limiter.reset()
    tok = csrf_of(client, "/login")
    assert client.post("/login", data={"email": "u@x.invalid", "password": PW, "csrf_token": tok}, follow_redirects=False).status_code == 303


def test_login_rate_limit_and_generic_error(client):
    msgs = set()
    for i in range(10):
        tok = csrf_of(client, "/login")
        r = client.post("/login", data={"email": "ghost@x.invalid", "password": "x", "csrf_token": tok})
        msgs.add(r.status_code)
    assert 429 in msgs and 401 in msgs
    client.app.state.cp.limiter.reset()
    r = client.post("/login", data={"email": "ghost@x.invalid", "password": "x", "csrf_token": csrf_of(client, "/login")})
    assert "Email or password is incorrect" in r.text


def test_csrf_required_on_all_browser_posts(client, seeded, clock):
    for path, data in [("/alerts/new", {"county": "kisumu"}), ("/community/new", {"place": "kisumu"}), ("/login", {"email": "a", "password": "b"}),
                       ("/register", {"email": "a@b.c"}), ("/start", {"county": "kisumu"}), ("/logout", {})]:
        assert client.post(path, data=data).status_code == 403, path
        assert client.post(path, data={**data, "csrf_token": "forged"}).status_code == 403, path
    make_user(seeded, "admin3@x.invalid", Role.ADMIN)
    sign_in(client, seeded, "admin3@x.invalid", clock)
    for path in ["/ops/ingest", "/ops/keys", "/ops/sources/kmd-cap", "/ops/users/1", "/ops/deliveries/1/retry", "/ops/moderation/1"]:
        assert client.post(path, data={"x": "1"}).status_code == 403, path


def test_session_cookie_flags_and_headers(client):
    r = client.get("/map")
    assert "default-src 'self'" in r.headers["content-security-policy"] and "script-src 'self'" in r.headers["content-security-policy"]
    assert r.headers["x-content-type-options"] == "nosniff" and r.headers["x-frame-options"] == "DENY"
    c = r.headers["set-cookie"].lower()
    assert "httponly" in c and "samesite=lax" in c
    assert "<script>" not in r.text.replace("<script id=\"places-json\" type=\"application/json\">", "").replace('<script src="/static/js/app.js" defer></script>', "")


def test_no_inline_event_handlers_or_external_resources(client):
    import re

    for p in ["/map", "/alerts/new", "/community/new", "/history"]:
        html = client.get(p).text
        assert not re.search(r"\son[a-z]+=", html), p
        assert not re.search(r'(src|href)="https?://', html.replace("https://example.invalid", "")), p


def test_open_redirect_blocked(client, seeded):
    make_user(seeded, "u2@x.invalid", Role.USER)
    tok = csrf_of(client, "/login")
    r = client.post("/login", data={"email": "u2@x.invalid", "password": PW, "csrf_token": tok, "next": "//evil.example"}, follow_redirects=False)
    assert r.headers["location"] == "/account"


def test_registration_password_policy_and_role(client, seeded):
    tok = csrf_of(client, "/register")
    assert client.post("/register", data={"email": "weak@x.invalid", "password": "short", "csrf_token": tok, "consent": "1"}).status_code == 422
    r = client.post("/register", data={"email": "new@x.invalid", "password": PW, "csrf_token": tok, "consent": "1"}, follow_redirects=False)
    assert r.status_code == 303
    assert seeded.scalar(select(User).where(User.email == "new@x.invalid")).role is Role.USER
    assert client.get("/ops", follow_redirects=False).status_code in (303, 403)


def test_idle_timeout_for_privileged(client, seeded, clock):
    make_user(seeded, "admin4@x.invalid", Role.ADMIN)
    sign_in(client, seeded, "admin4@x.invalid", clock)
    assert client.get("/ops").status_code == 200
    clock.advance(minutes=31)
    assert client.get("/ops", follow_redirects=False).status_code == 303


def test_api_key_scopes(client, seeded, clock, org):
    make_user(seeded, "op5@x.invalid", Role.OPERATOR, org=org.id)
    sign_in(client, seeded, "op5@x.invalid", clock)
    tok = csrf_of(client, "/ops/keys")
    shown = client.post("/ops/keys", data={"csrf_token": tok, "action": "create", "name": "partner", "scopes": ["notifications:write"]})
    key = __import__("re").findall(r"cpk_[A-Za-z0-9]+_[A-Za-z0-9_-]+", shown.text)[0]
    assert "cpk_" not in client.get("/ops/keys").text.replace("cpk_" + key.split("_")[1] + "_…", "")  # shown once only
    body = {"place_id": "kisumu", "hazards": ["rain"], "channels": ["email"], "email": "api@ok.invalid", "consent_obtained": True}
    from fastapi.testclient import TestClient

    anon = TestClient(client.app)
    assert anon.post("/api/v1/subscriptions", json=body).status_code == 401
    assert anon.post("/api/v1/subscriptions", json=body, headers={"Authorization": "Bearer cpk_bad_key"}).status_code == 401
    r = anon.post("/api/v1/subscriptions", json=body, headers={"Authorization": f"Bearer {key}"})
    assert r.status_code == 201 and r.json()["place_id"] == "kisumu"
    assert anon.post("/api/v1/subscriptions", json={**body, "consent_obtained": False}, headers={"X-API-Key": key}).status_code == 422
    assert anon.get("/api/v1/alerts", headers={"X-API-Key": key}).status_code == 403  # lacks alerts:read
    seeded.expire_all()
    k = seeded.scalar(select(ApiKey))
    assert key.split("_", 2)[2] not in k.key_hash and k.last_used_at is not None  # only a keyed hash is stored
    tok = csrf_of(client, "/ops/keys")
    client.post("/ops/keys", data={"csrf_token": tok, "action": "revoke", "id": str(k.id)})
    assert anon.post("/api/v1/subscriptions", json=body, headers={"X-API-Key": key}).status_code == 401


def test_api_alert_history_and_retry(client, seeded, clock, org):
    make_user(seeded, "op6@x.invalid", Role.ADMIN)
    sign_in(client, seeded, "op6@x.invalid", clock)
    shown = client.post("/ops/keys", data={"csrf_token": csrf_of(client, "/ops/keys"), "action": "create", "name": "r", "scopes": ["alerts:read", "notifications:write"]})
    key = __import__("re").findall(r"cpk_[A-Za-z0-9]+_[A-Za-z0-9_-]+", shown.text)[0]
    from fastapi.testclient import TestClient

    api = TestClient(client.app)
    h = {"X-API-Key": key}
    api.post("/api/v1/subscriptions", json={"place_id": "kisumu", "hazards": ["rain"], "channels": ["email"], "email": "a@bounce.invalid", "consent_obtained": True}, headers=h)
    alerts = api.get("/api/v1/alerts", headers=h).json()
    test_alert = [a for a in alerts if a["alert_class"] == "system_test"][0]
    dl = api.get(f"/api/v1/alerts/{test_alert['id']}/deliveries", headers=h).json()
    assert dl[0]["status"] == "bounced" and "bounce.invalid" not in str(dl)  # no recipient data in API output
    assert api.post(f"/api/v1/alerts/{test_alert['id']}/retry", headers=h).json() == {"retried": 1}


def test_audit_chain_tamper_evident(seeded, clock):
    for i in range(3):
        audit(seeded, clock, "a", "x", f"t{i}")
    assert verify_chain(seeded)
    row = seeded.scalars(select(AuditLog).order_by(AuditLog.id)).all()[1]
    row.detail = "tampered"
    seeded.flush()
    assert not verify_chain(seeded)


def test_staging_refuses_default_secret(settings, sf):
    from dataclasses import replace

    with pytest.raises(RuntimeError):
        create_app(replace(settings, env="staging", secret_key="dev-only-insecure-secret-change-me"), None, sf)


def test_test_clock_endpoint_only_in_test_env(settings, sf, clock):
    from dataclasses import replace

    from fastapi.testclient import TestClient

    ok = TestClient(create_app(settings, clock, sf)).post("/__test__/clock", json={"advance_minutes": 5})
    assert ok.status_code == 200
    assert TestClient(create_app(replace(settings, env="dev"), clock, sf)).post("/__test__/clock", json={"advance_minutes": 5}).status_code in (404, 405)


def test_migration_matches_models(tmp_path):
    from pathlib import Path

    from alembic import command
    from alembic.config import Config
    from sqlalchemy import create_engine, inspect

    import climatepulse.models  # noqa: F401
    from climatepulse.db import Base

    root = Path(__file__).resolve().parents[1]
    url = f"sqlite:///{tmp_path}/m.db"
    cfg = Config(str(root / "alembic.ini"))
    cfg.set_main_option("script_location", str(root / "migrations"))
    cfg.set_main_option("sqlalchemy.url", url)
    command.upgrade(cfg, "head")
    insp = inspect(create_engine(url))
    assert set(Base.metadata.tables) <= set(insp.get_table_names())
    for t, tbl in Base.metadata.tables.items():
        assert {c.name for c in tbl.columns} == {c["name"] for c in insp.get_columns(t)}, t
