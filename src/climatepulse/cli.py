"""Command line: database setup, demo seed, evaluation job, explicit live fetchers, account admin, server."""

from __future__ import annotations

import argparse
import getpass
import json
import os
import secrets
import sys
from pathlib import Path

from sqlalchemy import select

from . import alerts as engine
from .clock import Clock
from .config import get_settings
from .crypto import FieldCipher, derive_field_key, hash_password, password_problems
from .db import Base, make_engine, make_session_factory, session_scope
from .delivery_runner import providers
from .domain import Role
from .models import Place, Source, User, set_cipher


def _ctx():  # type: ignore[no-untyped-def]
    s = get_settings()
    set_cipher(FieldCipher(derive_field_key(s.secret_key, s.field_key)))
    eng = make_engine(s.database_url)
    return s, eng, make_session_factory(eng)


def cmd_init_db(a: argparse.Namespace) -> int:
    from alembic import command
    from alembic.config import Config

    root = Path(__file__).resolve().parents[2]
    cfg = Config(str(root / "alembic.ini"))
    cfg.set_main_option("script_location", str(root / "migrations"))
    command.upgrade(cfg, "head")
    print("database at head")
    return 0


def cmd_seed_demo(a: argparse.Namespace) -> int:
    from .seed import seed_demo, write_demo_credentials

    s, eng, sf = _ctx()
    Base.metadata.create_all(eng)
    pw = os.environ.get("CP_DEMO_PASSWORD") or ("Cp-" + secrets.token_urlsafe(12) + "9a")
    with session_scope(sf) as db:
        out = seed_demo(db, Clock(), s, demo_password=pw)
    write_demo_credentials(Path(".demo-credentials"), pw)
    print("seeded synthetic demo data:", json.dumps(out), "(demo credentials written to .demo-credentials, not committed)")
    return 0


def cmd_evaluate(a: argparse.Namespace) -> int:
    s, _, sf = _ctx()
    clock = Clock()
    with session_scope(sf) as db:
        mailer, sms = providers(db, clock)
        print(json.dumps(engine.evaluate(db, clock, mailer, sms, s)))
    return 0


def cmd_fetch_cap(a: argparse.Namespace) -> int:
    from .fetcher import LiveFetchRefused, fetch_cap

    s, _, sf = _ctx()
    with session_scope(sf) as db:
        src = db.get(Source, a.source)
        if src is None:
            print("unknown source", file=sys.stderr)
            return 2
        try:
            res = fetch_cap(db, src, Clock(), s, ack_terms=a.ack_unconfirmed_terms)
        except LiveFetchRefused as exc:
            print(f"refused: {exc}", file=sys.stderr)
            return 3
        print(json.dumps({"ingested": len(res), "accepted": sum(r.accepted for r in res)}))
    return 0


def cmd_fetch_forecast(a: argparse.Namespace) -> int:
    from .fetcher import LiveFetchRefused, fetch_forecast

    s, _, sf = _ctx()
    with session_scope(sf) as db:
        src, place = db.get(Source, a.source), db.get(Place, a.place)
        if src is None or place is None:
            print("unknown source or place", file=sys.stderr)
            return 2
        try:
            n = fetch_forecast(db, src, place, Clock(), s, ack_terms=a.ack_unconfirmed_terms)
        except LiveFetchRefused as exc:
            print(f"refused: {exc}", file=sys.stderr)
            return 3
        print(json.dumps({"stored": n}))
    return 0


def cmd_create_admin(a: argparse.Namespace) -> int:
    s, eng, sf = _ctx()
    pw = os.environ.get("CP_ADMIN_PASSWORD") or getpass.getpass("Password: ")
    probs = password_problems(pw)
    if probs:
        print(" ".join(probs), file=sys.stderr)
        return 2
    with session_scope(sf) as db:
        if db.scalar(select(User.id).where(User.email == a.email.lower())):
            print("exists", file=sys.stderr)
            return 2
        db.add(User(email=a.email.lower(), password_hash=hash_password(pw), role=Role.ADMIN, created_at=Clock().now()))
    print("admin created; TOTP enrolment happens at first sign-in")
    return 0


def cmd_serve(a: argparse.Namespace) -> int:
    import uvicorn

    uvicorn.run("climatepulse.web.factory:app", host=a.host, port=a.port, log_level="info")
    return 0


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="climatepulse")
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("init-db").set_defaults(fn=cmd_init_db)
    sub.add_parser("seed-demo").set_defaults(fn=cmd_seed_demo)
    sub.add_parser("evaluate-alerts", help="scheduled job: generate + dispatch alerts").set_defaults(fn=cmd_evaluate)
    f = sub.add_parser("fetch-cap", help="EXPLICIT live CAP fetch (off by default)")
    f.add_argument("--source", default="kmd-cap")
    f.add_argument("--ack-unconfirmed-terms", action="store_true")
    f.set_defaults(fn=cmd_fetch_cap)
    g = sub.add_parser("fetch-forecast", help="EXPLICIT live forecast fetch (off by default)")
    g.add_argument("--source", default="open-meteo")
    g.add_argument("--place", required=True)
    g.add_argument("--ack-unconfirmed-terms", action="store_true")
    g.set_defaults(fn=cmd_fetch_forecast)
    c = sub.add_parser("create-admin")
    c.add_argument("email")
    c.set_defaults(fn=cmd_create_admin)
    sv = sub.add_parser("serve")
    sv.add_argument("--host", default="127.0.0.1")
    sv.add_argument("--port", type=int, default=4381)
    sv.set_defaults(fn=cmd_serve)
    a = p.parse_args(argv)
    return int(a.fn(a))


if __name__ == "__main__":
    raise SystemExit(main())
