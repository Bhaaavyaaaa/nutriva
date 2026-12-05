"""
Nutrition routes: daily targets and meal recommendations.

Both require a completed profile (they read it to drive the engines). Kept thin -
all logic lives in the engines under app/engines.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.session import get_db
from app.engines import nutrition_engine
from app.engines.food_repository import Food, load_foods
from app.engines.recommendation_engine import (
    RemainingNeeds,
    allergy_filter,
    diet_filter,
    recommend,
)
from app.models.user import User
from app.schemas.nutrition import (
    FoodOut,
    RecommendationOut,
    RecommendationsResponse,
    TargetsResponse,
)
from app.services import profile_service

router = APIRouter(prefix="/nutrition", tags=["nutrition"])


def _require_profile(db: Session, user: User):
    profile = profile_service.get_engine_profile(db, user)
    if profile is None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Complete your health profile first.",
        )
    return profile


def _targets(profile) -> nutrition_engine.NutritionTargets:
    return nutrition_engine.calculate_targets(
        sex=profile.sex,
        weight_kg=profile.weight_kg,
        height_cm=profile.height_cm,
        age=profile.age,
        activity_level=profile.activity_level,
        goal=profile.goal,
        conditions=profile.conditions,
    )


@router.get("/targets", response_model=TargetsResponse)
def get_targets(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> TargetsResponse:
    profile = _require_profile(db, current_user)
    t = _targets(profile)
    return TargetsResponse(**t.__dict__)


def _food_out(f: Food) -> FoodOut:
    return FoodOut(
        id=f.id,
        name=f.name,
        calories=f.calories,
        protein=f.protein,
        carbohydrates=f.carbohydrates,
        fat=f.fat,
        fiber=f.fiber,
        serving_size=f.serving_size,
        serving_grams=f.serving_grams,
        dietary_type=f.dietary_type,
        allergens=list(f.allergens),
        tags=list(f.tags),
    )


@router.get("/foods", response_model=list[FoodOut])
def list_safe_foods(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[FoodOut]:
    """All foods that are safe + diet-compatible for this user - for the tracker
    search. Allergy + diet hard-filters are applied here too (never bypassed)."""
    profile = _require_profile(db, current_user)
    safe = diet_filter(
        allergy_filter(load_foods(), profile.allergies), profile.dietary_preference
    )
    return [_food_out(f) for f in safe]


@router.get("/recommendations", response_model=RecommendationsResponse)
def get_recommendations(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> RecommendationsResponse:
    profile = _require_profile(db, current_user)
    targets = _targets(profile)

    # Phase 3: no tracking yet, so "remaining" = full daily targets.
    # Phase 5 will subtract what's already logged today.
    needs = RemainingNeeds(
        protein_g=targets.protein_g,
        calories=targets.calories,
        fiber_g=targets.fiber_g,
    )

    all_foods = load_foods()
    safe = diet_filter(allergy_filter(all_foods, profile.allergies), profile.dietary_preference)

    recs = recommend(
        allergies=profile.allergies,
        dietary_preference=profile.dietary_preference,
        conditions=profile.conditions,
        needs=needs,
        limit=8,
    )

    return RecommendationsResponse(
        dietary_preference=profile.dietary_preference,
        excluded_allergens=profile.allergies,
        considered_conditions=profile.conditions,
        total_candidates=len(all_foods),
        safe_candidates=len(safe),
        recommendations=[
            RecommendationOut(
                food=_food_out(r.food),
                score=r.score,
                reasons=r.reasons,
                safe=r.safe,
            )
            for r in recs
        ],
    )
