"""Schemas for pantry and meal plans (V2)."""

from __future__ import annotations

from pydantic import BaseModel, Field


# --- Pantry ----------------------------------------------------------------- #
class PantryItemIn(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    quantity: float | None = Field(default=None, ge=0, le=100000)
    unit: str = Field(default="", max_length=24)


class PantryItemUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=120)
    quantity: float | None = Field(default=None, ge=0, le=100000)
    unit: str | None = Field(default=None, max_length=24)


class PantryItemOut(BaseModel):
    id: int
    name: str
    quantity: float | None
    unit: str
    food_id: str | None
    matched: bool


# --- Meal plan -------------------------------------------------------------- #
class GeneratePlanIn(BaseModel):
    meal_count: int = Field(default=4, ge=2, le=4)
    days: int = Field(default=1, ge=1, le=7)
    pantry_first: bool = True


class MealItemOut(BaseModel):
    id: int
    food_id: str
    food_name: str
    serving_size: str
    servings: float
    grams: float | None = None
    from_pantry: bool
    calories: float
    protein: float
    carbs: float
    fat: float
    fiber: float


class MealOut(BaseModel):
    id: int
    day_index: int
    meal_type: str
    time_label: str
    name: str
    reasons: list[str]
    items: list[MealItemOut]
    totals: dict[str, float]


class MealPlanOut(BaseModel):
    id: int
    days: int
    pantry_first: bool
    meals: list[MealOut]
    day_totals: dict[str, float]
    targets: dict[str, float]
    # Plain-language list of what tracking changed about today's plan
    # (Adaptive Recovery boosts, Habit Learning focus). Empty = base plan.
    adaptations: list[str] = []


class UpdateServingsIn(BaseModel):
    servings: float = Field(gt=0, le=10)


class SwapItemIn(BaseModel):
    food_id: str
    servings: float = Field(default=1.0, gt=0, le=10)


class SwapOptionOut(BaseModel):
    name: str
    items: list[MealItemOut]
    totals: dict[str, float]
    reasons: list[str]


class ShoppingLine(BaseModel):
    name: str
    serving_size: str
    total_servings: float
    have: bool


class ShoppingListOut(BaseModel):
    already_have: list[ShoppingLine]
    need_to_buy: list[ShoppingLine]
