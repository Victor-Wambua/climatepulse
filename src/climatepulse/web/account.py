"""Registration, sign-in (password + TOTP for operators/admins), sign-out and account page."""

from __future__ import annotations

from datetime import timedelta

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import RedirectResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..audit import audit
from ..crypto import hash_password, new_totp_secret, password_problems, totp_uri, totp_verify, verify_password
from ..domain import Role
from ..models import Subscription, User
from .deps import LOCKOUT, MAX_FAILED, client_ip, current_user, get_db, rate_limit, read_form, state
from .render import render

router = APIRouter()
DUMMY_HASH = hash_password("not-a-real-password-just-for-timing")


def _safe_next(n: str | None) -> str:
    return n if n and n.startswith("/") and not n.startswith("//") and "\\" not in n else "/account"


@router.get("/register", include_in_schema=False)
def register_form(request: Request, db: Session = Depends(get_db), user: User | None = Depends(current_user)):  # type: ignore[no-untyped-def]
    return render(request, "register.html", dict(errors={}, values={}), db=db, user=user)


@router.post("/register", include_in_schema=False)
async def register(request: Request, db: Session = Depends(get_db)):  # type: ignore[no-untyped-def]
    st = state(request)
    form = await read_form(request)
    rate_limit(request, "register", 5, 3600)
    email, pw = str(form.get("email", "")).strip().lower(), str(form.get("password", ""))
    errors: dict[str, str] = {}
    if "@" not in email or len(email) > 254:
        errors["email"] = "Enter a valid email address."
    probs = password_problems(pw)
    if probs:
        errors["password"] = " ".join(probs)
    if not form.get("consent"):
        errors["consent"] = "Please accept the privacy notice to register."
    if not errors and db.scalar(select(User.id).where(User.email == email)):
        errors["email"] = "We could not register with those details."
    if errors:
        return render(request, "register.html", dict(errors=errors, values={"email": email}), db=db, user=None, status=422)
    u = User(email=email, password_hash=hash_password(pw), role=Role.USER, created_at=st.clock.now())
    db.add(u)
    db.flush()
    audit(db, st.clock, email, "user.register", f"user:{u.id}", "", client_ip(request))
    request.session.clear()
    request.session.update({"uid": u.id, "seen": st.clock.now().timestamp(), "mfa": False})
    return RedirectResponse("/account", status_code=303)


@router.get("/login", include_in_schema=False)
def login_form(request: Request, db: Session = Depends(get_db), user: User | None = Depends(current_user)):  # type: ignore[no-untyped-def]
    return render(request, "login.html", dict(errors={}, next=_safe_next(request.query_params.get("next")), email=""), db=db, user=user)


@router.post("/login", include_in_schema=False)
async def login(request: Request, db: Session = Depends(get_db)):  # type: ignore[no-untyped-def]
    st = state(request)
    form = await read_form(request)
    email, pw = str(form.get("email", "")).strip().lower(), str(form.get("password", ""))
    nxt = _safe_next(str(form.get("next", "")))
    rate_limit(request, "login-ip", 20, 900)
    rate_limit(request, "login-acct", 8, 900, ident=email)
    user = db.scalar(select(User).where(User.email == email))
    now = st.clock.now()
    ok = False
    if user is None:
        verify_password(pw, DUMMY_HASH)  # equalise timing
    elif user.locked_until and user.locked_until > now:
        audit(db, st.clock, email, "login.locked", f"user:{user.id}", "", client_ip(request))
        db.commit()
        return render(request, "login.html", dict(errors={"form": "Too many failed attempts. Try again in 15 minutes."}, next=nxt, email=email), db=db, user=None, status=429)
    else:
        ok = verify_password(pw, user.password_hash) and user.active
        if not ok:
            user.failed_logins += 1
            if user.failed_logins >= MAX_FAILED:
                user.locked_until = now + LOCKOUT
                user.failed_logins = 0
    if not ok or user is None:
        audit(db, st.clock, email or "?", "login.fail", f"user:{user.id}" if user else "", "", client_ip(request))
        db.commit()
        return render(request, "login.html", dict(errors={"form": "Email or password is incorrect."}, next=nxt, email=email), db=db, user=None, status=401)
    user.failed_logins = 0
    request.session.clear()
    request.session["uid"] = user.id
    request.session["seen"] = now.timestamp()
    request.session["mfa"] = False
    if user.is_privileged:
        audit(db, st.clock, email, "login.password_ok", f"user:{user.id}", "awaiting TOTP", client_ip(request))
        return RedirectResponse(f"/login/mfa?next={nxt}", status_code=303)
    audit(db, st.clock, email, "login.ok", f"user:{user.id}", "", client_ip(request))
    return RedirectResponse(nxt, status_code=303)


def _half_user(request: Request, db: Session) -> User:
    uid = request.session.get("uid")
    user = db.get(User, uid) if uid else None
    if user is None or not user.is_privileged:
        raise HTTPException(303, headers={"Location": "/login"})
    return user


@router.get("/login/mfa", include_in_schema=False)
def mfa_form(request: Request, db: Session = Depends(get_db)):  # type: ignore[no-untyped-def]
    user = _half_user(request, db)
    secret = None
    if not user.totp_enabled:
        secret = request.session.get("totp_pending") or new_totp_secret()
        request.session["totp_pending"] = secret
    return render(request, "mfa.html", dict(errors={}, secret=secret, uri=totp_uri(secret, user.email) if secret else "", next=_safe_next(request.query_params.get("next"))), db=db, user=None)


@router.post("/login/mfa", include_in_schema=False)
async def mfa_submit(request: Request, db: Session = Depends(get_db)):  # type: ignore[no-untyped-def]
    st = state(request)
    form = await read_form(request)
    user = _half_user(request, db)
    rate_limit(request, "mfa", 8, 900, ident=str(user.id))
    code = str(form.get("code", ""))
    nxt = _safe_next(str(form.get("next", "")))
    enrolling = not user.totp_enabled
    secret = request.session.get("totp_pending") if enrolling else user.totp_secret
    if not secret or not totp_verify(secret, code, at=st.clock.now().timestamp()):
        audit(db, st.clock, user.email, "mfa.fail", f"user:{user.id}", "", client_ip(request))
        db.commit()
        return render(request, "mfa.html", dict(errors={"code": "That code is not valid. Check your authenticator and try again."}, secret=secret if enrolling else None,
                                                uri=totp_uri(secret, user.email) if (enrolling and secret) else "", next=nxt), db=db, user=None, status=401)
    if enrolling:
        user.totp_secret = secret
        user.totp_enabled = True
        request.session.pop("totp_pending", None)
        audit(db, st.clock, user.email, "mfa.enrolled", f"user:{user.id}", "", client_ip(request))
    uid = user.id
    request.session.clear()
    request.session.update({"uid": uid, "mfa": True, "seen": st.clock.now().timestamp()})
    audit(db, st.clock, user.email, "login.ok", f"user:{uid}", "mfa", client_ip(request))
    return RedirectResponse(nxt if nxt != "/account" or not user.is_privileged else "/ops", status_code=303)


@router.post("/logout", include_in_schema=False)
async def logout(request: Request, db: Session = Depends(get_db), user: User | None = Depends(current_user)):  # type: ignore[no-untyped-def]
    await read_form(request)
    if user:
        audit(db, state(request).clock, user.email, "logout", f"user:{user.id}", "", client_ip(request))
    request.session.clear()
    return RedirectResponse("/map", status_code=303)


@router.get("/account", include_in_schema=False)
def account(request: Request, db: Session = Depends(get_db), user: User | None = Depends(current_user)):  # type: ignore[no-untyped-def]
    if user is None:
        raise HTTPException(303, headers={"Location": "/login?next=/account"})
    subs = list(db.scalars(select(Subscription).where(Subscription.user_id == user.id, Subscription.active.is_(True))))
    return render(request, "account.html", dict(subs=subs), db=db, user=user)


_ = timedelta
