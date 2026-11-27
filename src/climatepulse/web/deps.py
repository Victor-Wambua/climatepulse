"""Request-scoped dependencies: DB session, state, auth, CSRF, rate limiting, RBAC."""

from __future__ import annotations

import hmac
import secrets
import time
from collections import defaultdict, deque
from collections.abc import Iterator
from dataclasses import dataclass, field
from datetime import timedelta

from fastapi import Depends, HTTPException, Request
from sqlalchemy.orm import Session, sessionmaker

from ..clock import Clock
from ..config import Settings
from ..domain import Role
from ..models import User


class RateLimiter:
    """Sliding-window limiter keyed by (bucket, identity). In-process: one worker only (documented in SECURITY.md)."""

    def __init__(self, clock: Clock):
        self.clock = clock
        self.hits: dict[tuple[str, str], deque[float]] = defaultdict(deque)
        self.enabled = True

    def allow(self, bucket: str, ident: str, limit: int, window_s: int) -> bool:
        if not self.enabled:
            return True
        now = self.clock.now().timestamp()
        dq = self.hits[(bucket, ident)]
        while dq and dq[0] <= now - window_s:
            dq.popleft()
        if len(dq) >= limit:
            return False
        dq.append(now)
        return True

    def reset(self) -> None:
        self.hits.clear()


@dataclass
class AppState:
    settings: Settings
    clock: Clock
    session_factory: sessionmaker[Session]
    limiter: RateLimiter
    started_at: float = field(default_factory=time.time)


def state(request: Request) -> AppState:
    return request.app.state.cp  # type: ignore[no-any-return]


def get_db(request: Request) -> Iterator[Session]:
    st = state(request)
    s = st.session_factory()
    try:
        yield s
        s.commit()
    except Exception:
        s.rollback()
        raise
    finally:
        s.close()


def client_ip(request: Request) -> str:
    return request.client.host if request.client else "unknown"


def rate_limit(request: Request, bucket: str, limit: int, window_s: int, ident: str | None = None) -> None:
    st = state(request)
    if not st.limiter.allow(bucket, ident or client_ip(request), limit, window_s):
        raise HTTPException(429, "Too many requests. Please wait a moment and try again.", headers={"Retry-After": str(window_s)})


# ---- CSRF (synchroniser token kept in the signed session cookie) ----
def csrf_token(request: Request) -> str:
    tok = request.session.get("csrf")
    if not tok:
        tok = secrets.token_urlsafe(32)
        request.session["csrf"] = tok
    return str(tok)


async def read_form(request: Request):  # type: ignore[no-untyped-def]
    """Parse a form body and verify its CSRF token. Use for every state-changing browser POST."""
    form = await request.form()
    sent = str(form.get("csrf_token", "")) or request.headers.get("x-csrf-token", "")
    want = request.session.get("csrf", "")
    if not want or not hmac.compare_digest(sent.encode(), str(want).encode()):
        raise HTTPException(403, "Security check failed (CSRF). Reload the page and try again.")
    return form


# ---- auth ----
def current_user(request: Request, db: Session = Depends(get_db)) -> User | None:
    uid = request.session.get("uid")
    if not uid:
        return None
    user = db.get(User, uid)
    st = state(request)
    if user is None or not user.active:
        request.session.clear()
        return None
    now = st.clock.now().timestamp()
    if user.is_privileged:
        if not request.session.get("mfa"):
            return None  # half-authenticated: password OK but TOTP not yet verified
        if now - float(request.session.get("seen", now)) > st.settings.session_idle_minutes * 60:
            request.session.clear()
            return None
    request.session["seen"] = now
    return user


def require_roles(*roles: Role):  # type: ignore[no-untyped-def]
    def dep(request: Request, user: User | None = Depends(current_user)) -> User:
        if user is None:
            if request.method == "GET":
                raise HTTPException(status_code=303, headers={"Location": f"/login?next={request.url.path}"})
            raise HTTPException(401, "Sign in required.")
        if user.role not in roles:
            raise HTTPException(403, "Your role cannot do that.")
        return user

    return dep


require_staff = require_roles(Role.OPERATOR, Role.ADMIN)
require_admin = require_roles(Role.ADMIN)
require_member = require_roles(Role.USER, Role.OBSERVER, Role.OPERATOR, Role.ADMIN)

LOCKOUT = timedelta(minutes=15)
MAX_FAILED = 5
