from __future__ import annotations

import re
import socket
from datetime import UTC, datetime
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from climatepulse.clock import FakeClock
from climatepulse.config import Settings
from climatepulse.crypto import FieldCipher, derive_field_key, hash_password, new_totp_secret
from climatepulse.db import Base, make_engine, make_session_factory
from climatepulse.domain import Role
from climatepulse.gazetteer import seed_places
from climatepulse.models import Organization, User, set_cipher
from climatepulse.seed import seed_demo
from climatepulse.sources.registry import seed_sources
from climatepulse.web.app import create_app

PW = "Correct-Horse-9-battery"
DATA = Path(__file__).parent / "data"


@pytest.fixture(autouse=True)
def no_network(monkeypatch, request):
    """No third-party network calls in tests. Loopback is only allowed for the e2e marker."""
    if request.node.get_closest_marker("e2e"):
        return

    def guard(*a, **k):
        raise RuntimeError("network access is blocked in tests")

    monkeypatch.setattr(socket.socket, "connect", guard)
    monkeypatch.setattr(socket, "create_connection", guard)


@pytest.fixture
def clock():
    return FakeClock(datetime(2026, 11, 27, 6, 0, tzinfo=UTC))


@pytest.fixture
def settings(tmp_path):
    return Settings(env="test", database_url="sqlite://", upload_dir=tmp_path / "uploads", secret_key="test-secret-key-not-for-prod")


@pytest.fixture
def sf(settings):
    set_cipher(FieldCipher(derive_field_key(settings.secret_key)))
    eng = make_engine("sqlite://")
    Base.metadata.create_all(eng)
    return make_session_factory(eng)


@pytest.fixture
def db(sf):
    s = sf()
    yield s
    s.rollback()
    s.close()


@pytest.fixture
def base(db):
    """Places + sources only (no demo data)."""
    seed_places(db)
    seed_sources(db)
    db.commit()
    return db


@pytest.fixture
def seeded(sf, settings, clock):
    s = sf()
    seed_demo(s, clock, settings, demo_password=PW)
    s.commit()
    yield s
    s.close()


@pytest.fixture
def app(settings, clock, sf):
    return create_app(settings, clock, sf)


@pytest.fixture
def client(app, seeded):
    return TestClient(app)


def csrf_of(client: TestClient, path: str) -> str:
    r = client.get(path)
    m = re.search(r'name="csrf_token" value="([^"]+)"', r.text)
    assert m, f"no csrf token on {path} ({r.status_code})"
    return m.group(1)


def make_user(db, email, role, org=None, totp=True):
    secret = new_totp_secret() if role in (Role.OPERATOR, Role.ADMIN) and totp else None
    u = db.query(User).filter_by(email=email).first()
    if u is None:
        u = User(email=email, password_hash=hash_password(PW), role=role, org_id=org, totp_secret=secret, totp_enabled=bool(secret),
                 created_at=datetime(2026, 11, 1, tzinfo=UTC))
        db.add(u)
    else:
        u.role, u.org_id, u.totp_secret, u.totp_enabled = role, org, secret, bool(secret)
    db.commit()
    return u


def sign_in(client: TestClient, db, email, clock):
    from climatepulse.crypto import totp_now

    tok = csrf_of(client, "/login")
    r = client.post("/login", data={"email": email, "password": PW, "csrf_token": tok, "next": "/ops"}, follow_redirects=False)
    assert r.status_code == 303, r.text[:200]
    u = db.query(User).filter_by(email=email).first()
    db.refresh(u)
    if u.is_privileged:
        tok = csrf_of(client, "/login/mfa")
        code = totp_now(u.totp_secret, at=clock.now().timestamp())
        r = client.post("/login/mfa", data={"code": code, "csrf_token": tok, "next": "/ops"}, follow_redirects=False)
        assert r.status_code == 303, r.text[:300]


@pytest.fixture
def org(seeded):
    return seeded.query(Organization).first()


def cap_text(name: str, clock, **kw):
    from climatepulse.seed import cap_fixture_text

    return cap_fixture_text(name, clock.now(), **kw)
