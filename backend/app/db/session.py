"""
SQLAlchemy engine, session factory, and declarative Base.

The only DB-specific detail is `connect_args` for SQLite (needed because the
TestClient and Uvicorn touch the connection from different threads). Swapping
NUTRIVA_DATABASE_URL to Postgres requires no code change here.
"""

from __future__ import annotations

from collections.abc import Generator

from sqlalchemy import create_engine, event
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.core.config import get_settings

settings = get_settings()

_is_sqlite = settings.database_url.startswith("sqlite")

engine = create_engine(
    settings.database_url,
    connect_args={"check_same_thread": False} if _is_sqlite else {},
    pool_pre_ping=True,
    future=True,
)

if _is_sqlite:
    # SQLite ignores foreign keys (and so ON DELETE CASCADE) unless asked per
    # connection. Without this, deleting a meal plan left its meals behind and
    # they re-attached to the next plan that reused the id.
    @event.listens_for(engine, "connect")
    def _sqlite_fk_on(dbapi_conn, _):  # pragma: no cover - trivial
        cur = dbapi_conn.cursor()
        cur.execute("PRAGMA foreign_keys=ON")
        cur.close()

SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, future=True)


class Base(DeclarativeBase):
    """Declarative base all ORM models inherit from."""


def get_db() -> Generator[Session, None, None]:
    """FastAPI dependency: yields a session and always closes it."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
