"""
NUTRIVA API entrypoint.

Run locally:
    uvicorn app.main:app --reload

For the prototype we create tables on startup with create_all(). A production
deployment would use Alembic migrations instead; noted in the README.
"""

from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import api_router
from app.core.config import get_settings
from app.db.session import Base, engine
from app.db.upgrade import add_missing_columns

# Import models so their tables are registered on Base.metadata before create_all.
import app.models  # noqa: F401,E402

settings = get_settings()


@asynccontextmanager
async def lifespan(_: FastAPI):
    Base.metadata.create_all(bind=engine)
    add_missing_columns(engine, Base.metadata)  # upgrade older nutriva.db files
    yield


app = FastAPI(
    title=settings.app_name,
    version="0.1.0",
    description="Adaptive nutrition decision-support prototype - academic use only.",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_origin_regex=settings.cors_origin_regex or None,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_router, prefix="/api")


@app.get("/api/health", tags=["meta"])
def health() -> dict[str, object]:
    """Liveness probe + a hint at whether the AI layer is configured."""
    return {"status": "ok", "ai_enabled": settings.ai_enabled}
