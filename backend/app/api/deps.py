"""
Shared FastAPI dependencies.

`get_current_user` is the gate every protected route depends on. It turns a
bearer token into a User row, or raises 401. Because downstream routes receive
the *authenticated* user object, they can scope all queries to `current_user.id`
and never leak another user's data.
"""

from __future__ import annotations

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.security import decode_access_token
from app.db.session import get_db
from app.models.user import User

# auto_error=False so we can raise our own consistent 401 shape.
_bearer = HTTPBearer(auto_error=False)

_CREDENTIALS_EXC = HTTPException(
    status_code=status.HTTP_401_UNAUTHORIZED,
    detail="Not authenticated",
    headers={"WWW-Authenticate": "Bearer"},
)


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer),
    db: Session = Depends(get_db),
) -> User:
    if credentials is None or not credentials.credentials:
        raise _CREDENTIALS_EXC

    payload = decode_access_token(credentials.credentials)
    if payload is None or payload.get("type") != "access":
        raise _CREDENTIALS_EXC

    subject = payload.get("sub")
    if subject is None:
        raise _CREDENTIALS_EXC

    user = db.get(User, int(subject))
    if user is None:
        raise _CREDENTIALS_EXC
    return user
