"""Profile + catalog routes."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.rules import catalog as cat
from app.schemas.profile import (
    CatalogResponse,
    ProfileRead,
    ProfileUpsert,
)
from app.services import profile_service

router = APIRouter(tags=["profile"])


@router.get("/catalog", response_model=CatalogResponse)
def get_catalog() -> CatalogResponse:
    """Option sets for the onboarding UI (conditions, allergens, enums)."""
    return CatalogResponse(
        sexes=cat.as_options(cat.SEXES),
        goals=cat.as_options(cat.GOALS),
        activity_levels=cat.as_options(cat.ACTIVITY_LEVELS),
        dietary_preferences=cat.as_options(cat.DIETARY_PREFERENCES),
        work_patterns=cat.as_options(cat.WORK_PATTERNS),
        conditions=cat.as_options(cat.CONDITIONS),
        allergens=cat.as_options(cat.ALLERGENS),
        cuisines=cat.as_options(cat.CUISINES),
        concerns=cat.as_options(cat.CONCERNS),
    )


@router.get("/profile", response_model=ProfileRead)
def read_profile(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ProfileRead:
    profile = profile_service.get_profile(db, current_user)
    if profile is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No profile yet. Complete onboarding first.",
        )
    return profile


@router.put("/profile", response_model=ProfileRead)
def upsert_profile(
    payload: ProfileUpsert,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ProfileRead:
    return profile_service.upsert_profile(db, current_user, payload)
