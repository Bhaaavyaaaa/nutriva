"""API router aggregator. Phase 2+ routers register here."""

from fastapi import APIRouter

from app.api import (
    auth,
    demo,
    mealplan,
    medical,
    nutrition,
    pantry,
    profile,
    tracking,
)

api_router = APIRouter()
api_router.include_router(auth.router)
api_router.include_router(profile.router)
api_router.include_router(nutrition.router)
api_router.include_router(medical.router)
api_router.include_router(tracking.router)
api_router.include_router(pantry.router)
api_router.include_router(mealplan.router)
api_router.include_router(demo.router)

__all__ = ["api_router"]
