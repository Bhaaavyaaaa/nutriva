"""Tracking, dashboard, and insights routes (Phases 5-7)."""

from __future__ import annotations

import datetime as dt

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.engines.food_repository import load_foods
from app.schemas.tracking import (
    CopyMealIn,
    CopyMealOut,
    DashboardResponse,
    DaySummary,
    FoodLogCreate,
    FoodLogOut,
    FoodLogUpdate,
    InsightsResponse,
    RecentFoodOut,
    WaterLogCreate,
    WaterLogOut,
)
from app.services import dashboard_service, profile_service
from app.services import tracking_service as tk

router = APIRouter(tags=["tracking"])


def _require_profile(db: Session, user: User):
    if profile_service.get_profile(db, user) is None:
        raise HTTPException(status_code=409, detail="Complete your health profile first.")


def _today() -> dt.date:
    return dt.date.today()


@router.post("/food-log", response_model=FoodLogOut, status_code=status.HTTP_201_CREATED)
def create_food_log(
    payload: FoodLogCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> FoodLogOut:
    _require_profile(db, current_user)
    servings = payload.servings
    if payload.grams is not None:
        food = _foods_by_id().get(payload.food_id)
        if food is None:
            raise HTTPException(status_code=404, detail="Unknown food.")
        servings = _grams_to_servings(payload.grams, food)
    try:
        entry = tk.log_food(
            db, current_user, food_id=payload.food_id, servings=servings,
            meal=payload.meal, log_date=payload.log_date or _today(),
        )
    except ValueError:
        raise HTTPException(status_code=404, detail="Unknown food.")
    return _log_out(entry)


def _grams_to_servings(grams: float, food) -> float:
    servings = round(grams / (food.serving_grams or 100), 3)
    if not 0 < servings <= 10:
        raise HTTPException(
            status_code=422,
            detail=f"That's more than 10 servings of {food.name}. Check the amount.",
        )
    return servings


def _log_out(e) -> FoodLogOut:
    food = _foods_by_id().get(e.food_id)
    return FoodLogOut(
        id=e.id, food_id=e.food_id, food_name=e.food_name, meal=e.meal,
        servings=e.servings, calories=e.calories, protein=e.protein,
        carbs=e.carbs, fat=e.fat, fiber=e.fiber,
        grams=round(e.servings * food.serving_grams) if food else None,
        serving_size=food.serving_size if food else "",
    )


def _foods_by_id() -> dict:
    return {f.id: f for f in load_foods()}


@router.get("/food-log/recent", response_model=list[RecentFoodOut])
def recent_foods(
    current_user: User = Depends(get_current_user), db: Session = Depends(get_db),
):
    """Recently eaten foods (safety-filtered) for one-tap logging."""
    from app.api.nutrition import _food_out

    foods = _foods_by_id()
    return [
        RecentFoodOut(food=_food_out(foods[r["food_id"]]), last_servings=r["last_servings"], times=r["times"])
        for r in tk.recent_foods(db, current_user) if r["food_id"] in foods
    ]


@router.patch("/food-log/{log_id}", response_model=FoodLogOut)
def update_food_log(
    log_id: int, payload: FoodLogUpdate,
    current_user: User = Depends(get_current_user), db: Session = Depends(get_db),
):
    servings = payload.servings
    if payload.grams is not None:
        existing = next((e for e in tk.food_logs_by_id(db, current_user, log_id)), None)
        food = _foods_by_id().get(existing.food_id) if existing else None
        if food is None:
            raise HTTPException(status_code=404, detail="Log entry not found.")
        servings = _grams_to_servings(payload.grams, food)
    entry = tk.update_food_log(db, current_user, log_id, servings=servings, meal=payload.meal)
    if entry is None:
        raise HTTPException(status_code=404, detail="Log entry not found.")
    return _log_out(entry)


@router.post("/food-log/copy", response_model=CopyMealOut, status_code=status.HTTP_201_CREATED)
def copy_meal(
    payload: CopyMealIn,
    current_user: User = Depends(get_current_user), db: Session = Depends(get_db),
):
    """Copy a meal (or a whole day) - e.g. "same breakfast as yesterday"."""
    _require_profile(db, current_user)
    if payload.from_date == payload.to_date:
        raise HTTPException(status_code=400, detail="Pick a different day to copy from.")
    created, skipped = tk.copy_meal(
        db, current_user, from_date=payload.from_date, to_date=payload.to_date, meal=payload.meal,
    )
    return CopyMealOut(created=[_log_out(c) for c in created], skipped=skipped)


@router.get("/favorites", response_model=list[str])
def list_favorites(
    current_user: User = Depends(get_current_user), db: Session = Depends(get_db),
):
    """Starred food ids (only foods that are still safe for the user)."""
    return tk.favorite_ids(db, current_user)


@router.put("/favorites/{food_id}", status_code=status.HTTP_204_NO_CONTENT)
def add_favorite(
    food_id: str,
    current_user: User = Depends(get_current_user), db: Session = Depends(get_db),
):
    _require_profile(db, current_user)
    if food_id not in _foods_by_id():
        raise HTTPException(status_code=404, detail="Unknown food.")
    if not tk.set_favorite(db, current_user, food_id, True):
        raise HTTPException(status_code=400, detail="That food isn't safe for your profile.")


@router.delete("/favorites/{food_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_favorite(
    food_id: str,
    current_user: User = Depends(get_current_user), db: Session = Depends(get_db),
):
    tk.set_favorite(db, current_user, food_id, False)


@router.get("/food-log", response_model=list[FoodLogOut])
def list_food_log(
    date: dt.date | None = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[FoodLogOut]:
    day = date or _today()
    return [_log_out(e) for e in tk.food_logs_for_date(db, current_user, day)]


@router.delete("/food-log/{log_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_food_log(
    log_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not tk.delete_food_log(db, current_user, log_id):
        raise HTTPException(status_code=404, detail="Log entry not found.")


@router.post("/water-log", status_code=status.HTTP_201_CREATED)
def create_water_log(
    payload: WaterLogCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    _require_profile(db, current_user)
    entry = tk.log_water(
        db, current_user, amount_ml=payload.amount_ml, log_date=payload.log_date or _today()
    )
    return {"id": entry.id, "amount_ml": entry.amount_ml}


@router.get("/water-log", response_model=list[WaterLogOut])
def list_water_log(
    date: dt.date | None = None,
    current_user: User = Depends(get_current_user), db: Session = Depends(get_db),
):
    return [WaterLogOut(id=w.id, amount_ml=w.amount_ml)
            for w in tk.water_logs_for_date(db, current_user, date or _today())]


@router.delete("/water-log/{log_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_water_log(
    log_id: int,
    current_user: User = Depends(get_current_user), db: Session = Depends(get_db),
):
    if not tk.delete_water_log(db, current_user, log_id):
        raise HTTPException(status_code=404, detail="Water entry not found.")


@router.get("/day-summary", response_model=DaySummary)
def get_day_summary(
    date: dt.date | None = None,
    current_user: User = Depends(get_current_user), db: Session = Depends(get_db),
):
    """Totals vs targets for any day - powers the tracker's date navigation."""
    _require_profile(db, current_user)
    return DaySummary(**tk.day_summary(db, current_user, date or _today()))


@router.get("/dashboard", response_model=DashboardResponse)
def get_dashboard(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> DashboardResponse:
    _require_profile(db, current_user)
    return DashboardResponse(**dashboard_service.build_dashboard(db, current_user, today=_today()))


@router.get("/insights", response_model=InsightsResponse)
def get_insights(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> InsightsResponse:
    _require_profile(db, current_user)
    return InsightsResponse(**dashboard_service.build_insights(db, current_user, today=_today()))
