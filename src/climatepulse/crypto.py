"""Password hashing (scrypt), TOTP (RFC 6238), field encryption and token helpers. Standard library + cryptography."""

from __future__ import annotations

import base64
import hashlib
import hmac
import secrets
import struct
import time
from urllib.parse import quote

from cryptography.fernet import Fernet, InvalidToken

_SCRYPT = (2**14, 8, 1)


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    n, r, p = _SCRYPT
    dk = hashlib.scrypt(password.encode(), salt=salt, n=n, r=r, p=p, dklen=32)
    return f"scrypt${n}${r}${p}${base64.b64encode(salt).decode()}${base64.b64encode(dk).decode()}"


def verify_password(password: str, stored: str) -> bool:
    try:
        scheme, n, r, p, salt_b, dk_b = stored.split("$")
        if scheme != "scrypt":
            return False
        dk = hashlib.scrypt(password.encode(), salt=base64.b64decode(salt_b), n=int(n), r=int(r), p=int(p), dklen=32)
        return hmac.compare_digest(dk, base64.b64decode(dk_b))
    except (ValueError, TypeError):
        return False


def password_problems(password: str) -> list[str]:
    out = []
    if len(password) < 12:
        out.append("Use at least 12 characters.")
    if password.lower() == password or password.upper() == password:
        out.append("Mix upper and lower case letters.")
    if not any(c.isdigit() for c in password):
        out.append("Include at least one digit.")
    return out


# ---- TOTP (RFC 6238, SHA-1, 6 digits, 30 s) ----
def new_totp_secret() -> str:
    return base64.b32encode(secrets.token_bytes(20)).decode().rstrip("=")


def _hotp(secret_b32: str, counter: int, digits: int = 6) -> str:
    key = base64.b32decode(secret_b32 + "=" * (-len(secret_b32) % 8), casefold=True)
    digest = hmac.new(key, struct.pack(">Q", counter), hashlib.sha1).digest()  # noqa: S324 (RFC 6238 mandates HMAC-SHA1 for compat)
    off = digest[-1] & 0x0F
    code = (struct.unpack(">I", digest[off : off + 4])[0] & 0x7FFFFFFF) % (10**digits)
    return str(code).zfill(digits)


def totp_now(secret_b32: str, at: float | None = None, step: int = 30) -> str:
    return _hotp(secret_b32, int((time.time() if at is None else at) // step))


def totp_verify(secret_b32: str, code: str, at: float | None = None, window: int = 1, step: int = 30) -> bool:
    code = (code or "").strip()
    if not (code.isdigit() and len(code) == 6):
        return False
    t = int((time.time() if at is None else at) // step)
    return any(hmac.compare_digest(_hotp(secret_b32, t + d), code) for d in range(-window, window + 1))


def totp_uri(secret_b32: str, account: str, issuer: str = "ClimatePulse") -> str:
    return f"otpauth://totp/{quote(issuer)}:{quote(account)}?secret={secret_b32}&issuer={quote(issuer)}&digits=6&period=30"


# ---- field encryption ----
def derive_field_key(secret_key: str, field_key: str = "") -> bytes:
    if field_key:
        return field_key.encode()
    return base64.urlsafe_b64encode(hashlib.sha256(("fields:" + secret_key).encode()).digest())


class FieldCipher:
    def __init__(self, key: bytes):
        self._f = Fernet(key)

    def encrypt(self, plain: str) -> str:
        return self._f.encrypt(plain.encode()).decode()

    def decrypt(self, token: str) -> str:
        try:
            return self._f.decrypt(token.encode()).decode()
        except InvalidToken as exc:
            raise ValueError("cannot decrypt field") from exc


def token_urlsafe(n: int = 24) -> str:
    return secrets.token_urlsafe(n)


def hash_token(value: str, secret_key: str) -> str:
    return hmac.new(secret_key.encode(), value.encode(), hashlib.sha256).hexdigest()


def sha256_hex(data: bytes | str) -> str:
    if isinstance(data, str):
        data = data.encode()
    return hashlib.sha256(data).hexdigest()
