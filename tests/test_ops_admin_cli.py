import json

from sqlalchemy import select

from climatepulse import cli
from climatepulse.domain import Role
from climatepulse.models import AuditLog, EmergencyContact, GuidanceItem, Source, User
from conftest import csrf_of, make_user, sign_in


def admin(client, seeded, clock):
    make_user(seeded, "adm@x.invalid", Role.ADMIN)
    sign_in(client, seeded, "adm@x.invalid", clock)


def test_admin_source_config_and_audit(client, seeded, clock):
    admin(client, seeded, clock)
    tok = csrf_of(client, "/ops/sources")
    r = client.post("/ops/sources/kmd-cap", data={"csrf_token": tok, "enabled": "on", "max_age_minutes": "15", "allowed_senders": "a@x.invalid, b@x.invalid"})
    assert r.status_code == 200
    seeded.expire_all()
    s = seeded.get(Source, "kmd-cap")
    assert s.enabled and s.max_age_minutes == 15 and s.allowed_senders == ["a@x.invalid", "b@x.invalid"] and not s.live_fetch_enabled
    assert "source.config" in [a.action for a in seeded.scalars(select(AuditLog))]
    assert "Audit log" in client.get("/ops/audit").text and "intact" in client.get("/ops/audit").text


def test_guidance_approval_needs_reviewer_and_citation(client, seeded, clock):
    admin(client, seeded, clock)
    g = seeded.scalar(select(GuidanceItem))
    tok = csrf_of(client, "/ops/content")
    assert client.post(f"/ops/content/guidance/{g.id}", data={"csrf_token": tok, "action": "approve"}).status_code == 422
    client.post(f"/ops/content/guidance/{g.id}", data={"csrf_token": tok, "action": "approve", "reviewer": "J. Reviewer", "citation": "NDOC flood guide 2025"})
    seeded.expire_all()
    g = seeded.get(GuidanceItem, g.id)
    assert g.status == "approved" and g.reviewer == "J. Reviewer" and g.reviewed_on
    assert "Reviewed by J. Reviewer" in client.get("/prepare").text


def test_contact_verification_needs_source(client, seeded, clock):
    admin(client, seeded, clock)
    c = seeded.scalar(select(EmergencyContact))
    tok = csrf_of(client, "/ops/content")
    assert client.post(f"/ops/content/contact/{c.id}", data={"csrf_token": tok, "number": "123"}).status_code == 422
    client.post(f"/ops/content/contact/{c.id}", data={"csrf_token": tok, "number": "0000 TEST", "source_citation": "Example official page"})
    seeded.expire_all()
    assert seeded.get(EmergencyContact, c.id).verified


def test_user_admin_cannot_self_modify_and_new_privilege_requires_new_mfa(client, seeded, clock):
    admin(client, seeded, clock)
    me = seeded.scalar(select(User).where(User.email == "adm@x.invalid"))
    other = make_user(seeded, "plain@x.invalid", Role.USER)
    tok = csrf_of(client, "/ops/users")
    assert client.post(f"/ops/users/{me.id}", data={"csrf_token": tok, "role": "user", "active": "on"}).status_code == 422
    client.post(f"/ops/users/{other.id}", data={"csrf_token": tok, "role": "operator", "active": "on"})
    seeded.expire_all()
    u = seeded.get(User, other.id)
    assert u.role is Role.OPERATOR and not u.totp_enabled


def test_operator_cannot_see_other_orgs_keys_or_admin_pages(client, seeded, clock, org):
    make_user(seeded, "o@x.invalid", Role.OPERATOR, org=org.id)
    sign_in(client, seeded, "o@x.invalid", clock)
    assert client.get("/ops/users").status_code == 403 and client.get("/ops/sources").status_code == 403
    assert client.post("/ops/sources/kmd-cap", data={"csrf_token": csrf_of(client, "/ops/keys"), "enabled": "on"}).status_code == 403


def test_ops_dashboard_and_deliveries_pages(client, seeded, clock):
    admin(client, seeded, clock)
    d = client.get("/ops").text
    assert "Source health" in d and "Recent ingest log" in d and "well_formed_cap_1_2" in d
    assert "Deliveries" in client.get("/ops/deliveries").text


def test_cli_commands(tmp_path, monkeypatch, capsys):
    db = tmp_path / "cli.db"
    monkeypatch.setenv("CP_DATABASE_URL", f"sqlite:///{db}")
    monkeypatch.setenv("CP_DEMO_PASSWORD", "Demo-Password-123x")
    monkeypatch.chdir(tmp_path)
    assert cli.main(["init-db"]) == 0
    assert cli.main(["seed-demo"]) == 0
    assert json.loads((tmp_path / ".demo-credentials").read_text())["accounts"]
    assert cli.main(["evaluate-alerts"]) == 0
    assert '"official_generated"' in capsys.readouterr().out
    # live fetch commands refuse by default
    assert cli.main(["fetch-cap"]) == 3
    assert cli.main(["fetch-forecast", "--place", "nairobi"]) == 3
    assert cli.main(["fetch-cap", "--source", "nope"]) == 2
    monkeypatch.setenv("CP_ADMIN_PASSWORD", "Admin-Password-123x")
    assert cli.main(["create-admin", "boss@x.invalid"]) == 0
    assert cli.main(["create-admin", "boss@x.invalid"]) == 2
    monkeypatch.setenv("CP_ADMIN_PASSWORD", "weak")
    assert cli.main(["create-admin", "w@x.invalid"]) == 2
