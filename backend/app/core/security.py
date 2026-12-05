"""
Security primitives: password hashing and JWT access tokens.

Design notes for the viva:
- Passwords are hashed with bcrypt (per-password random salt, work factor 12).
  Plain-text passwords are never stored or logged.
- Auth is stateless: a signed JWT carries the user id (`sub`) and an expiry.
  The server trusts the signature, so no session table is needed for the prototype.
"""

from __future__ import annotations

import datetime as dt

import bcrypt
import jwt

from app.core.config import get_settings

settings = get_settings()

_BCRYPT_ROUNDS = 12


# --------------------------------------------------------------------------- #
# Password hashing
# --------------------------------------------------------------------------- #
def hash_password(plain_password: str) -> str:
    """Return a bcrypt hash (salt embedded) as a UTF-8 string safe to store."""
    salt = bcrypt.gensalt(rounds=_BCRYPT_ROUNDS)
    digest = bcrypt.hashpw(plain_password.encode("utf-8"), salt)
    return digest.decode("utf-8")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Constant-time comparison of a candidate password against a stored hash."""
    try:
        return bcrypt.checkpw(
            plain_password.encode("utf-8"), hashed_password.encode("utf-8")
        )
    except (ValueError, TypeError):
        # Malformed hash in the DB -> treat as a failed login, never crash.
        return False


# --------------------------------------------------------------------------- #
# JWT access tokens
# --------------------------------------------------------------------------- #
def create_access_token(subject: str | int) -> str:
    """Create a signed JWT whose `sub` claim is the user id."""
    now = dt.datetime.now(dt.timezone.utc)
    expire = now + dt.timedelta(minutes=settings.access_token_expire_minutes)
    payload = {
        "sub": str(subject),
        "iat": int(now.timestamp()),
        "exp": int(expire.timestamp()),
        "type": "access",
    }
    return jwt.encode(payload, settings.secret_key, algorithm=settings.jwt_algorithm)


def decode_access_token(token: str) -> dict | None:
    """Return the token payload, or None if it is invalid or expired."""
    try:
        return jwt.decode(
            token, settings.secret_key, algorithms=[settings.jwt_algorithm]
        )
    except jwt.PyJWTError:
        return None
