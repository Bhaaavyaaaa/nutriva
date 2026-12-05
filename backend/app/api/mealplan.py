"""Meal-plan routes (V2): generate, get, customize, swap, shopping list."""

from __future__ import annotations

import datetime as dt

from fastapi import APIRouter, Body, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.session import get_db
from app.engines.meal_generator import PlannedMeal
from app.models.mealplan import Meal, MealPlan
from app.models.user import User
from app.schemas.mealplan import (
    GeneratePlanIn,
    MealItemOut,
    MealOut,
    MealPlanOut,
    ShoppingListOut,
    SwapItemIn,
    SwapOptionOut,
    UpdateServingsIn,
)
from app.services import mealplan_service as mp
from app.services import profile_service
from app.services import tracking_service as tk

router = APIRouter(prefix="/meal-plan", tags=["meal-plan"])


def _require_profile(db: Session, user: User):
    if profile_service.get_profile(db, user) is None:
        raise HTTPException(status_code=409, detail="Complete your health profile first.")


def _grams(food_id: str, servings: float) -> float | None:
    from app.engines.food_repository import load_foods

    food = next((f for f in load_foods() if f.id == food_id), None)
    return round(food.serving_grams * servings) if food else None


def _item_out(i) -> MealItemOut:
    return MealItemOut(
        id=i.id, food_id=i.food_id, food_name=i.food_name, serving_size=i.serving_size,
        servings=i.servings, grams=_grams(i.food_id, i.servings), from_pantry=i.from_pantry,
        calories=round(i.base_calories * i.servings, 1),
        protein=round(i.base_protein * i.servings, 1),
        carbs=round(i.base_carbs * i.servings, 1),
        fat=round(i.base_fat * i.servings, 1),
        fiber=round(i.base_fiber * i.servings, 1),
    )


def _meal_totals(meal: Meal) -> dict[str, float]:
    items = [_item_out(i) for i in meal.items]
    return {
        "calories": round(sum(i.calories for i in items), 1),
        "protein": round(sum(i.protein for i in items), 1),
        "carbs": round(sum(i.carbs for i in items), 1),
        "fat": round(sum(i.fat for i in items), 1),
        "fiber": round(sum(i.fiber for i in items), 1),
    }


def _meal_out(meal: Meal) -> MealOut:
    return MealOut(
        id=meal.id, day_index=meal.day_index, meal_type=meal.meal_type,
        time_label=meal.time_label, name=meal.name,
        reasons=[r for r in (meal.reasons_text or "").split("\n") if r],
        items=[_item_out(i) for i in meal.items],
        totals=_meal_totals(meal),
    )


def _plan_out(db: Session, user: User, plan: MealPlan) -> MealPlanOut:
    meals = sorted(plan.meals, key=lambda m: (m.day_index, _order(m.meal_type)))
    meal_outs = [_meal_out(m) for m in meals]
    day0 = [m for m in meal_outs if m.day_index == 0]
    day_totals = {
        k: round(sum(m.totals[k] for m in day0), 1)
        for k in ("calories", "protein", "carbs", "fat", "fiber")
    }
    t = tk.targets_for(db, user)
    today = mp.day_targets(db, user, dt.date.today())
    targets = {
        "calories": round(today.calories), "protein": round(today.protein),
        "carbs": t.carbs_g, "fat": t.fat_g, "fiber": t.fiber_g,
    }
    adaptations = profile_service.report_adjustment_notes(db, user) + list(today.notes)
    if any("recurring protein gap" in r for m in meal_outs for r in m.reasons):
        adaptations.append("Protein-dense foods favoured: Habit Learning found a recurring protein gap")
    return MealPlanOut(
        id=plan.id, days=plan.days, pantry_first=plan.pantry_first,
        meals=meal_outs, day_totals=day_totals, targets=targets,
        adaptations=adaptations,
    )


def _order(meal_type: str) -> int:
    return {"breakfast": 0, "lunch": 1, "snack": 2, "dinner": 3}.get(meal_type, 9)


@router.post("/generate", response_model=MealPlanOut, status_code=status.HTTP_201_CREATED)
def generate(
    payload: GeneratePlanIn,
    current_user: User = Depends(get_current_user), db: Session = Depends(get_db),
):
    _require_profile(db, current_user)
    plan = mp.generate_and_save(
        db, current_user, meal_count=payload.meal_count, days=payload.days,
        pantry_first=payload.pantry_first,
    )
    if not plan.meals:
        raise HTTPException(
            status_code=422,
            detail="No safe meal could be generated with your current restrictions. "
                   "Try relaxing a non-safety preference or adding pantry items.",
        )
    return _plan_out(db, current_user, plan)


@router.get("", response_model=MealPlanOut)
def get_current_plan(
    current_user: User = Depends(get_current_user), db: Session = Depends(get_db),
):
    plan = mp.get_plan(db, current_user)
    if plan is None:
        raise HTTPException(status_code=404, detail="No meal plan yet. Generate one.")
    return _plan_out(db, current_user, plan)


@router.patch("/meals/{meal_id}/items/{item_id}", response_model=MealOut)
def update_servings(
    meal_id: int, item_id: int, payload: UpdateServingsIn,
    current_user: User = Depends(get_current_user), db: Session = Depends(get_db),
):
    meal = mp.update_item_servings(db, current_user, meal_id, item_id, payload.servings)
    if meal is None:
        raise HTTPException(status_code=404, detail="Meal or item not found.")
    return _meal_out(meal)


@router.delete("/meals/{meal_id}/items/{item_id}", response_model=MealOut)
def remove_item(
    meal_id: int, item_id: int,
    current_user: User = Depends(get_current_user), db: Session = Depends(get_db),
):
    meal = mp.remove_item(db, current_user, meal_id, item_id)
    if meal is None:
        raise HTTPException(status_code=404, detail="Meal or item not found.")
    return _meal_out(meal)


@router.get("/meals/{meal_id}/swap-options", response_model=list[SwapOptionOut])
def swap_options(
    meal_id: int,
    current_user: User = Depends(get_current_user), db: Session = Depends(get_db),
):
    options: list[PlannedMeal] = mp.swap_options(db, current_user, meal_id)
    out: list[SwapOptionOut] = []
    for pm in options:
        totals = pm.totals()
        out.append(SwapOptionOut(
            name=pm.name,
            items=[MealItemOut(
                id=0, food_id=i.food.id, food_name=i.food.name,
                serving_size=i.food.serving_size, servings=i.servings,
                grams=round(i.food.serving_grams * i.servings), from_pantry=i.from_pantry, calories=i.calories, protein=i.protein,
                carbs=i.carbs, fat=i.fat, fiber=i.fiber,
            ) for i in pm.items],
            totals=totals, reasons=pm.reasons,
        ))
    return out


@router.post("/meals/{meal_id}/swap", response_model=MealOut)
def apply_swap(
    meal_id: int,
    items: list[SwapItemIn] | list[str] = Body(...),
    current_user: User = Depends(get_current_user), db: Session = Depends(get_db),
):
    """Apply a swap. Body: the option's items [{food_id, servings}] (preferred,
    keeps the previewed portions) or a plain list of food ids (1 serving each)."""
    pairs = [(i, 1.0) if isinstance(i, str) else (i.food_id, i.servings) for i in items]
    try:
        meal = mp.apply_swap(db, current_user, meal_id, pairs)
    except mp.UnsafeSwapError:
        raise HTTPException(
            status_code=400,
            detail="Swap refused: it includes a food outside your safe list.",
        )
    if meal is None:
        raise HTTPException(status_code=404, detail="Meal not found.")
    return _meal_out(meal)


@router.get("/shopping-list", response_model=ShoppingListOut)
def shopping_list(
    current_user: User = Depends(get_current_user), db: Session = Depends(get_db),
):
    return ShoppingListOut(**mp.shopping_list(db, current_user))
