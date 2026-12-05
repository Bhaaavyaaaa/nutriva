"""Schemas for tracking, dashboard, and insights."""

from __future__ import annotations

import datetime as dt

from typing import Literal

from pydantic import BaseModel, Field, field_validator

from app.schemas.nutrition import FoodOut


# --- Logging ---------------------------------------------------------------- #
MealSlot = Literal["breakfast", "lunch", "dinner", "snack"]
MAX_HISTORY_DAYS = 365


def _check_log_date(v: dt.date | None) -> dt.date | None:
    """Past days can be filled in; the future can't be logged."""
    if v is None:
        return v
    today = dt.date.today()
    if v > today:
        raise ValueError("You can't log food or water for a future date.")
    if (today - v).days > MAX_HISTORY_DAYS:
        raise ValueError("That date is too far in the past.")
    return v


class FoodLogCreate(BaseModel):
    food_id: str
    # Bounded so a typo (or a negative number) can't corrupt the day's totals.
    servings: float = Field(default=1.0, gt=0, le=10)
    # Alternative to servings: the amount in grams (or ml for drinks).
    grams: float | None = Field(default=None, gt=0, le=3000)
    meal: MealSlot = "snack"
    log_date: dt.date | None = None  # defaults to today server-side

    _v_date = field_validator("log_date")(_check_log_date)


class FoodLogUpdate(BaseModel):
    servings: float | None = Field(default=None, gt=0, le=10)
    grams: float | None = Field(default=None, gt=0, le=3000)
    meal: MealSlot | None = None


class CopyMealIn(BaseModel):
    from_date: dt.date
    to_date: dt.date
    meal: MealSlot | None = None   # None = copy the whole day

    _v_dates = field_validator("from_date", "to_date")(_check_log_date)


class WaterLogCreate(BaseModel):
    amount_ml: int = Field(gt=0, le=5000)
    log_date: dt.date | None = None

    _v_date = field_validator("log_date")(_check_log_date)


class WaterLogOut(BaseModel):
    id: int
    amount_ml: int


class FoodLogOut(BaseModel):
    id: int
    food_id: str
    food_name: str
    meal: str
    servings: float
    grams: float | None = None        # servings x serving weight
    serving_size: str = ""
    calories: float
    protein: float
    carbs: float
    fat: float
    fiber: float


class CopyMealOut(BaseModel):
    created: list[FoodLogOut]
    skipped: int   # foods no longer safe for you, not copied


class RecentFoodOut(BaseModel):
    food: FoodOut
    last_servings: float
    times: int


class DayNutrient(BaseModel):
    key: str
    label: str
    unit: str
    consumed: float
    target: float
    recovery_boost: float
    remaining: float
    percent: int


class DaySummary(BaseModel):
    date: str
    nutrients: list[DayNutrient]
    water: DayNutrient
    meals_logged: int


# --- Dashboard -------------------------------------------------------------- #
class NutrientState(BaseModel):
    key: str
    label: str
    consumed: float
    base_target: float
    recovery_boost: float
    effective_target: float
    remaining: float
    percent: int
    unit: str


class RecoveryAllocation(BaseModel):
    date: str
    amount: float


class ActiveRecovery(BaseModel):
    nutrient: str
    deficit: float
    total_allocated: float
    allocations: list[RecoveryAllocation]
    note: str
    origin_date: str


class DashboardResponse(BaseModel):
    date: str
    overall_percent: int
    nutrients: list[NutrientState]
    water: NutrientState
    priority_nutrient: str | None
    priority_message: str
    adaptive_recommendation: str
    why: str
    ai_generated_why: bool
    active_recovery: list[ActiveRecovery]
    meals_logged: int


# --- Insights --------------------------------------------------------------- #
class PatternOut(BaseModel):
    key: str
    title: str
    detail: str
    accent: str


class InsightsResponse(BaseModel):
    patterns: list[PatternOut]
    active_recovery: list[ActiveRecovery]
    tracked_days: int
