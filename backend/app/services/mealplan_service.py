"""
Meal-plan service (V2): generate/persist plans, customize them, shopping list.

Composes the deterministic engines. The safe food pool is built with the exact
same hard-filters used everywhere else (allergy -> diet -> dislikes), so a plan
can never contain an unsafe food. This is the second validation layer required
by the spec: even a swap or regenerate draws only from the safe pool.
"""

from __future__ import annotations

import datetime as dt
import secrets
from dataclasses import dataclass, field

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.engines.food_repository import Food, load_foods
from app.engines.meal_generator import (
    GenerationInput,
    PlannedMeal,
    generate_plan,
    swap_alternatives,
)
from app.engines.recommendation_engine import (
    allergy_filter,
    diet_filter,
    dislikes_filter,
)
from app.models.mealplan import Meal, MealItem, MealPlan
from app.models.user import User
from app.services import pantry_service, profile_service
from app.services import tracking_service as tk


def _safe_pool(profile) -> list[Food]:
    """The user's safe, diet-compatible, non-disliked food pool."""
    pool = allergy_filter(load_foods(), profile.allergies)
    pool = diet_filter(pool, profile.dietary_preference)
    pool = dislikes_filter(pool, profile.dislikes)
    return pool


def is_food_safe(profile, food: Food) -> bool:
    """Validator: would this food survive the hard-filters? (second layer)."""
    return food in _safe_pool(profile)


@dataclass
class DayTargets:
    """Targets the planner aims at for one plan day (base + adaptive changes)."""

    calories: float
    protein: float
    notes: list[str] = field(default_factory=list)


def day_targets(db: Session, user: User, day: dt.date) -> DayTargets:
    """Effective calorie/protein targets for `day`.

    This is where tracking feeds back into planning: an active Adaptive
    Recovery allocation for that date raises the target the planner sizes
    meals to, so a missed protein day really does reshape the next plan.
    """
    base = tk.targets_for(db, user)
    p_boost = tk.recovery_boost(db, user, "protein", day)
    c_boost = tk.recovery_boost(db, user, "calories", day)
    notes = []
    if p_boost > 0:
        notes.append(f"+{p_boost:g} g protein from Adaptive Recovery (an earlier shortfall)")
    if c_boost > 0:
        notes.append(f"+{c_boost:g} kcal from Adaptive Recovery (an earlier shortfall)")
    return DayTargets(base.calories + c_boost, base.protein_g + p_boost, notes)


def _gen_input(
    db: Session, user: User, *, meal_count: int, pantry_first: bool, seed: int,
    day: dt.date,
) -> GenerationInput:
    profile = profile_service.get_engine_profile(db, user)
    if profile is None:
        raise ValueError("profile required")
    t = day_targets(db, user, day)
    pantry_ids = pantry_service.pantry_food_ids(db, user) if pantry_first else set()
    habit_keys = {p.key for p in tk.detect_habits(db, user, today=dt.date.today())}
    return GenerationInput(
        safe_pool=_safe_pool(profile),
        conditions=profile.conditions,
        pantry_food_ids=pantry_ids,
        daily_calories=t.calories,
        daily_protein=t.protein,
        meal_count=meal_count,
        seed=seed,
        # Habit Learning -> planning: a recurring protein gap makes the planner
        # favour protein-dense anchors.
        focus_protein="protein_gap" in habit_keys,
    )


def generate_and_save(
    db: Session, user: User, *, meal_count: int, days: int, pantry_first: bool,
    today: dt.date | None = None, seed: int | None = None,
) -> MealPlan:
    today = today or dt.date.today()
    # A fresh seed per generation so "Regenerate" gives a different plan; pass
    # an explicit seed for a reproducible plan (tests, demo).
    base_seed = seed if seed is not None else secrets.randbelow(1_000_000)
    # Replace any existing plan (one active plan per user for the prototype).
    # ORM deletes so the meals/items cascade on every database.
    for old in db.scalars(select(MealPlan).where(MealPlan.user_id == user.id)):
        db.delete(old)
    db.flush()

    plan = MealPlan(user_id=user.id, days=days, pantry_first=pantry_first)
    db.add(plan)
    db.flush()

    for d in range(days):
        gi = _gen_input(
            db, user, meal_count=meal_count, pantry_first=pantry_first,
            seed=base_seed * 1009 + d, day=today + dt.timedelta(days=d),
        )
        for pm in generate_plan(gi):
            if pm.items:  # never persist an empty meal
                _persist_meal(db, user, plan, d, pm)

    db.commit()
    db.refresh(plan)
    return plan


def _persist_meal(db: Session, user: User, plan: MealPlan, day: int, pm: PlannedMeal) -> Meal:
    meal = Meal(
        plan_id=plan.id, user_id=user.id, day_index=day, meal_type=pm.meal_type,
        time_label=pm.time, name=pm.name or pm.meal_type.title(),
        reasons_text="\n".join(pm.reasons),
    )
    db.add(meal)
    db.flush()
    for it in pm.items:
        db.add(MealItem(
            meal_id=meal.id, food_id=it.food.id, food_name=it.food.name,
            serving_size=it.food.serving_size, servings=it.servings,
            from_pantry=it.from_pantry,
            base_calories=it.food.calories, base_protein=it.food.protein,
            base_carbs=it.food.carbohydrates, base_fat=it.food.fat,
            base_fiber=it.food.fiber,
        ))
    return meal


def get_plan(db: Session, user: User) -> MealPlan | None:
    return db.scalar(
        select(MealPlan).where(MealPlan.user_id == user.id).order_by(MealPlan.created_at.desc())
    )


def get_meal(db: Session, user: User, meal_id: int) -> Meal | None:
    return db.scalar(
        select(Meal).where(Meal.id == meal_id, Meal.user_id == user.id)
    )


def update_item_servings(
    db: Session, user: User, meal_id: int, item_id: int, servings: float
) -> Meal | None:
    meal = get_meal(db, user, meal_id)
    if meal is None:
        return None
    item = next((i for i in meal.items if i.id == item_id), None)
    if item is None:
        return None
    item.servings = max(0.0, round(servings, 2))
    db.commit()
    db.refresh(meal)
    return meal


def remove_item(db: Session, user: User, meal_id: int, item_id: int) -> Meal | None:
    meal = get_meal(db, user, meal_id)
    if meal is None:
        return None
    item = next((i for i in meal.items if i.id == item_id), None)
    if item is None:
        return None
    db.delete(item)
    db.commit()
    db.refresh(meal)
    return meal


def swap_options(db: Session, user: User, meal_id: int, count: int = 3) -> list[PlannedMeal]:
    meal = get_meal(db, user, meal_id)
    if meal is None:
        return []
    gi = _gen_input(
        db, user, meal_count=_meal_count_of(db, user),
        pantry_first=meal.plan.pantry_first, seed=meal.id * 31,
        day=dt.date.today() + dt.timedelta(days=meal.day_index),
    )
    exclude = {i.food_id for i in meal.items}
    return swap_alternatives(
        PlannedMeal(meal_type=meal.meal_type, time=meal.time_label, name=meal.name),
        gi, exclude, count=count,
    )


class UnsafeSwapError(ValueError):
    """Raised when a swap request names a food outside the user's safe pool."""


def apply_swap(
    db: Session, user: User, meal_id: int, items: list[tuple[str, float]]
) -> Meal | None:
    """Replace a meal's items with the chosen alternative.

    `items` is [(food_id, servings), ...] exactly as the swap preview showed,
    so the applied meal matches the preview. Validation layer: if ANY food is
    outside the safe pool the whole swap is refused - an unsafe request is
    never partially applied.
    """
    meal = get_meal(db, user, meal_id)
    if meal is None:
        return None
    profile = profile_service.get_engine_profile(db, user)
    pool = {f.id: f for f in _safe_pool(profile)}
    unsafe = [fid for fid, _ in items if fid not in pool]
    if unsafe or not items:
        raise UnsafeSwapError(unsafe)
    for i in list(meal.items):
        db.delete(i)
    db.flush()
    pantry_ids = pantry_service.pantry_food_ids(db, user)
    chosen = [(pool[fid], servings) for fid, servings in items]
    for f, servings in chosen:
        db.add(MealItem(
            meal_id=meal.id, food_id=f.id, food_name=f.name,
            serving_size=f.serving_size, servings=servings,
            from_pantry=f.id in pantry_ids,
            base_calories=f.calories, base_protein=f.protein,
            base_carbs=f.carbohydrates, base_fat=f.fat, base_fiber=f.fiber,
        ))
    meal.name = " + ".join(f.name for f, _ in chosen[:3])
    meal.reasons_text = "Swapped to a safe alternative that fits your restrictions."
    db.commit()
    db.refresh(meal)
    return meal


def _meal_count_of(db: Session, user: User) -> int:
    plan = get_plan(db, user)
    if not plan:
        return 4
    day0 = [m for m in plan.meals if m.day_index == 0]
    return len(day0) or 4


def shopping_list(db: Session, user: User) -> dict:
    plan = get_plan(db, user)
    have: dict[str, dict] = {}
    buy: dict[str, dict] = {}
    if not plan:
        return {"already_have": [], "need_to_buy": []}
    for meal in plan.meals:
        for it in meal.items:
            bucket = have if it.from_pantry else buy
            row = bucket.setdefault(
                it.food_name,
                {"name": it.food_name, "serving_size": it.serving_size,
                 "total_servings": 0.0, "have": it.from_pantry},
            )
            row["total_servings"] = round(row["total_servings"] + it.servings, 1)
    return {
        "already_have": list(have.values()),
        "need_to_buy": list(buy.values()),
    }
