"""
Tracking service - the integration hub for Phases 5-7.

Ties together: food/water logs, nutrition targets, active recovery allocations,
and habit detection. Provides the numbers the dashboard, tracker, and insights
endpoints render.

Key idea: today's *effective* target for a nutrient =
    base_target + active recovery allocations landing on today.
And *remaining* = effective_target - logged_so_far_today.
"""

from __future__ import annotations

import datetime as dt
import json

from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from app.engines import nutrition_engine
from app.engines.food_repository import load_foods
from app.engines.habit_engine import DayTotals, detect_patterns
from app.engines.recovery_engine import active_allocation_for, plan_recovery
from app.models.tracking import FoodLog, RecoveryEvent, WaterLog
from app.models.user import User
from app.rules.recovery_config import MIN_DEFICIT
from app.services import profile_service


# --------------------------------------------------------------------------- #
# Targets
# --------------------------------------------------------------------------- #
def targets_for(db: Session, user: User) -> nutrition_engine.NutritionTargets:
    profile = profile_service.get_engine_profile(db, user)
    if profile is None:
        raise ValueError("profile required")
    return nutrition_engine.calculate_targets(
        sex=profile.sex, weight_kg=profile.weight_kg, height_cm=profile.height_cm,
        age=profile.age, activity_level=profile.activity_level,
        goal=profile.goal, conditions=profile.conditions,
    )


# --------------------------------------------------------------------------- #
# Logging
# --------------------------------------------------------------------------- #
def log_food(
    db: Session, user: User, *, food_id: str, servings: float, meal: str,
    log_date: dt.date,
) -> FoodLog:
    food = next((f for f in load_foods() if f.id == food_id), None)
    if food is None:
        raise ValueError("unknown food")
    entry = FoodLog(
        user_id=user.id, food_id=food.id, food_name=food.name, meal=meal,
        servings=servings, log_date=log_date,
        calories=round(food.calories * servings, 1),
        protein=round(food.protein * servings, 1),
        carbs=round(food.carbohydrates * servings, 1),
        fat=round(food.fat * servings, 1),
        fiber=round(food.fiber * servings, 1),
    )
    db.add(entry)
    db.commit()
    db.refresh(entry)
    return entry


def delete_food_log(db: Session, user: User, log_id: int) -> bool:
    entry = db.scalar(
        select(FoodLog).where(FoodLog.id == log_id, FoodLog.user_id == user.id)
    )
    if entry is None:
        return False
    db.delete(entry)
    db.commit()
    return True


def log_water(db: Session, user: User, *, amount_ml: int, log_date: dt.date) -> WaterLog:
    entry = WaterLog(user_id=user.id, amount_ml=amount_ml, log_date=log_date)
    db.add(entry)
    db.commit()
    db.refresh(entry)
    return entry


def food_logs_for_date(db: Session, user: User, day: dt.date) -> list[FoodLog]:
    return list(
        db.scalars(
            select(FoodLog)
            .where(FoodLog.user_id == user.id, FoodLog.log_date == day)
            .order_by(FoodLog.created_at)
        )
    )


def _sum_food(db: Session, user: User, day: dt.date) -> dict[str, float]:
    row = db.execute(
        select(
            func.coalesce(func.sum(FoodLog.calories), 0),
            func.coalesce(func.sum(FoodLog.protein), 0),
            func.coalesce(func.sum(FoodLog.carbs), 0),
            func.coalesce(func.sum(FoodLog.fat), 0),
            func.coalesce(func.sum(FoodLog.fiber), 0),
            func.count(FoodLog.id),
            func.count(func.distinct(FoodLog.meal)),
        ).where(FoodLog.user_id == user.id, FoodLog.log_date == day)
    ).one()
    return {
        "calories": float(row[0]), "protein": float(row[1]), "carbs": float(row[2]),
        "fat": float(row[3]), "fiber": float(row[4]), "count": int(row[5]),
        # distinct meal slots (breakfast/lunch/...) - 3 items at lunch = 1 meal
        "meals": int(row[6]),
    }


def _sum_water(db: Session, user: User, day: dt.date) -> int:
    total = db.scalar(
        select(func.coalesce(func.sum(WaterLog.amount_ml), 0)).where(
            WaterLog.user_id == user.id, WaterLog.log_date == day
        )
    )
    return int(total or 0)


# --------------------------------------------------------------------------- #
# Recovery
# --------------------------------------------------------------------------- #
def expire_recovery(db: Session, user: User, *, today: dt.date) -> None:
    """Mark events whose last allocated day is in the past as expired."""
    changed = False
    for ev in active_recovery(db, user):
        dates = json.loads(ev.allocations_json or "{}")
        if not dates or max(dates) < today.isoformat():
            ev.status = "expired"
            changed = True
    if changed:
        db.commit()


def active_recovery(db: Session, user: User) -> list[RecoveryEvent]:
    return list(
        db.scalars(
            select(RecoveryEvent).where(
                RecoveryEvent.user_id == user.id, RecoveryEvent.status == "active"
            )
        )
    )


def recovery_boost(db: Session, user: User, nutrient: str, day: dt.date) -> float:
    """Total recovery added to `nutrient` on `day` from all active events."""
    boost = 0.0
    for ev in active_recovery(db, user):
        if ev.nutrient == nutrient:
            boost += active_allocation_for(json.loads(ev.allocations_json), day)
    return round(boost, 1)


def run_recovery(db: Session, user: User, *, today: dt.date) -> list[RecoveryEvent]:
    """
    Look at the most recent COMPLETED day (yesterday). If protein fell short,
    create a recovery event (idempotent per origin_date+nutrient). This is the
    adaptive step: a past shortfall reshapes upcoming targets.
    """
    expire_recovery(db, user, today=today)
    targets = targets_for(db, user)
    yesterday = today - dt.timedelta(days=1)
    created: list[RecoveryEvent] = []

    # Only if the user actually tracked something yesterday.
    y = _sum_food(db, user, yesterday)
    if y["count"] == 0:
        return created

    for nutrient, consumed, target in [
        ("protein", y["protein"], targets.protein_g),
        ("calories", y["calories"], targets.calories),
    ]:
        deficit = target - consumed
        if deficit < MIN_DEFICIT.get(nutrient, 0):
            continue
        # Idempotency: skip if an event already exists for this day+nutrient.
        exists = db.scalar(
            select(RecoveryEvent).where(
                RecoveryEvent.user_id == user.id,
                RecoveryEvent.nutrient == nutrient,
                RecoveryEvent.origin_date == yesterday,
            )
        )
        if exists:
            continue
        plan = plan_recovery(nutrient=nutrient, deficit=deficit, start_date=yesterday)
        if not plan.redistributed:
            continue
        ev = RecoveryEvent(
            user_id=user.id, nutrient=nutrient, origin_date=yesterday,
            deficit=plan.deficit, allocations_json=json.dumps(plan.allocations),
            window_days=len(plan.allocations), status="active",
        )
        db.add(ev)
        created.append(ev)

    if created:
        db.commit()
        for ev in created:
            db.refresh(ev)
    return created


# --------------------------------------------------------------------------- #
# Habit history (for the habit engine)
# --------------------------------------------------------------------------- #
def day_history(db: Session, user: User, *, today: dt.date, lookback: int) -> list[DayTotals]:
    targets = targets_for(db, user)
    profile = profile_service.get_engine_profile(db, user)
    water_target = targets.water_ml
    out: list[DayTotals] = []
    for i in range(1, lookback + 1):
        day = today - dt.timedelta(days=i)
        f = _sum_food(db, user, day)
        if f["count"] == 0 and _sum_water(db, user, day) == 0:
            continue  # untracked day - skip
        out.append(
            DayTotals(
                date=day.isoformat(),
                protein=f["protein"], protein_target=targets.protein_g,
                water_ml=_sum_water(db, user, day), water_target=water_target,
                calories=f["calories"], calories_target=targets.calories,
                meals_logged=f["meals"],
            )
        )
    return out


def detect_habits(db: Session, user: User, *, today: dt.date):
    from app.rules.recovery_config import HABIT_LOOKBACK_DAYS

    history = day_history(db, user, today=today, lookback=HABIT_LOOKBACK_DAYS)
    return detect_patterns(history)


# --------------------------------------------------------------------------- #
# Food diary helpers (portions, any-day history, recent, favourites, copy)
# --------------------------------------------------------------------------- #
def _safe_food_ids(db: Session, user: User) -> set[str]:
    """Foods the user may be OFFERED (allergy + diet hard-filters).

    Recent foods, favourites and "copy a meal" are shortcuts that suggest
    food, so they go through the same safety filters as search - a food that
    became unsafe (new allergy, report concern) never comes back via a shortcut.
    """
    from app.engines.recommendation_engine import allergy_filter, diet_filter

    profile = profile_service.get_engine_profile(db, user)
    if profile is None:
        return set()
    safe = diet_filter(allergy_filter(load_foods(), profile.allergies), profile.dietary_preference)
    return {f.id for f in safe}


def food_logs_by_id(db: Session, user: User, log_id: int) -> list[FoodLog]:
    return list(db.scalars(select(FoodLog).where(FoodLog.id == log_id, FoodLog.user_id == user.id)))


def update_food_log(
    db: Session, user: User, log_id: int, *, servings: float | None, meal: str | None
) -> FoodLog | None:
    entry = db.scalar(select(FoodLog).where(FoodLog.id == log_id, FoodLog.user_id == user.id))
    if entry is None:
        return None
    if servings is not None and servings != entry.servings:
        food = next((f for f in load_foods() if f.id == entry.food_id), None)
        if food is not None:
            entry.calories = round(food.calories * servings, 1)
            entry.protein = round(food.protein * servings, 1)
            entry.carbs = round(food.carbohydrates * servings, 1)
            entry.fat = round(food.fat * servings, 1)
            entry.fiber = round(food.fiber * servings, 1)
        else:  # food no longer in the dataset: scale the snapshot
            ratio = servings / entry.servings
            for col in ("calories", "protein", "carbs", "fat", "fiber"):
                setattr(entry, col, round(getattr(entry, col) * ratio, 1))
        entry.servings = servings
    if meal is not None:
        entry.meal = meal
    db.commit()
    db.refresh(entry)
    return entry


def water_logs_for_date(db: Session, user: User, day: dt.date) -> list[WaterLog]:
    return list(db.scalars(
        select(WaterLog).where(WaterLog.user_id == user.id, WaterLog.log_date == day)
        .order_by(WaterLog.created_at)
    ))


def delete_water_log(db: Session, user: User, log_id: int) -> bool:
    entry = db.scalar(select(WaterLog).where(WaterLog.id == log_id, WaterLog.user_id == user.id))
    if entry is None:
        return False
    db.delete(entry)
    db.commit()
    return True


def day_summary(db: Session, user: User, day: dt.date) -> dict:
    """Totals vs targets for ANY day (the dashboard only covers today).

    Targets include any Adaptive Recovery allocation landing on that day, so
    a past day shows the target the user actually had. Water is never boosted.
    """
    t = targets_for(db, user)
    food = _sum_food(db, user, day)
    water = _sum_water(db, user, day)

    def row(key, label, consumed, base, unit):
        boost = recovery_boost(db, user, key, day) if key in ("protein", "calories") else 0.0
        target = base + boost
        return {
            "key": key, "label": label, "unit": unit, "consumed": round(consumed, 1),
            "target": round(target, 1), "recovery_boost": round(boost, 1),
            "remaining": round(max(0.0, target - consumed), 1),
            "percent": max(0, min(100, round(consumed / target * 100))) if target else 100,
        }

    return {
        "date": day.isoformat(),
        "nutrients": [
            row("calories", "Calories", food["calories"], t.calories, "kcal"),
            row("protein", "Protein", food["protein"], t.protein_g, "g"),
            row("carbs", "Carbs", food["carbs"], t.carbs_g, "g"),
            row("fat", "Fat", food["fat"], t.fat_g, "g"),
            row("fiber", "Fibre", food["fiber"], t.fiber_g, "g"),
        ],
        "water": row("water", "Water", water, t.water_ml, "ml"),
        "meals_logged": food["meals"],
    }


def recent_foods(db: Session, user: User, limit: int = 12) -> list[dict]:
    """Foods logged in the last 30 days, most recent first, with the usual portion."""
    since = dt.date.today() - dt.timedelta(days=30)
    rows = db.scalars(
        select(FoodLog).where(FoodLog.user_id == user.id, FoodLog.log_date >= since)
        .order_by(FoodLog.log_date.desc(), FoodLog.created_at.desc())
    )
    safe = _safe_food_ids(db, user)
    seen: dict[str, dict] = {}
    for r in rows:
        if r.food_id not in safe:
            continue
        if r.food_id not in seen:
            seen[r.food_id] = {"food_id": r.food_id, "last_servings": r.servings, "times": 0}
        seen[r.food_id]["times"] += 1
    return list(seen.values())[:limit]


def favorite_ids(db: Session, user: User) -> list[str]:
    from app.models.tracking import FavoriteFood

    safe = _safe_food_ids(db, user)
    return [
        fid for fid in db.scalars(
            select(FavoriteFood.food_id).where(FavoriteFood.user_id == user.id)
            .order_by(FavoriteFood.created_at)
        ) if fid in safe
    ]


def set_favorite(db: Session, user: User, food_id: str, on: bool) -> bool:
    from app.models.tracking import FavoriteFood

    if on and food_id not in _safe_food_ids(db, user):
        return False
    existing = db.scalar(select(FavoriteFood).where(
        FavoriteFood.user_id == user.id, FavoriteFood.food_id == food_id))
    if on and existing is None:
        db.add(FavoriteFood(user_id=user.id, food_id=food_id))
    elif not on and existing is not None:
        db.delete(existing)
    db.commit()
    return True


def copy_meal(
    db: Session, user: User, *, from_date: dt.date, to_date: dt.date, meal: str | None
) -> tuple[list[FoodLog], int]:
    """Copy one meal (or the whole day) from one date to another.

    Returns (created entries, number skipped because the food is no longer
    safe for the user).
    """
    q = select(FoodLog).where(FoodLog.user_id == user.id, FoodLog.log_date == from_date)
    if meal:
        q = q.where(FoodLog.meal == meal)
    source = list(db.scalars(q.order_by(FoodLog.created_at)))
    safe = _safe_food_ids(db, user)
    created: list[FoodLog] = []
    skipped = 0
    for s in source:
        if s.food_id not in safe:
            skipped += 1
            continue
        copy = FoodLog(
            user_id=user.id, food_id=s.food_id, food_name=s.food_name, meal=s.meal,
            servings=s.servings, log_date=to_date, calories=s.calories,
            protein=s.protein, carbs=s.carbs, fat=s.fat, fiber=s.fiber,
        )
        db.add(copy)
        created.append(copy)
    db.commit()
    for c in created:
        db.refresh(c)
    return created, skipped
