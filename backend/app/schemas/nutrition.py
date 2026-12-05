"""Schemas for nutrition targets and meal recommendations."""

from __future__ import annotations

from pydantic import BaseModel


class TargetsResponse(BaseModel):
    calories: int
    protein_g: int
    carbs_g: int
    fat_g: int
    fiber_g: int
    water_ml: int
    bmr: int
    tdee: int
    rationale: dict[str, str]


class FoodOut(BaseModel):
    id: str
    name: str
    calories: float
    protein: float
    carbohydrates: float
    fat: float
    fiber: float
    serving_size: str
    serving_grams: int = 100   # weight of 1 serving, for logging in grams
    dietary_type: str
    allergens: list[str]
    tags: list[str]


class RecommendationOut(BaseModel):
    food: FoodOut
    score: float
    reasons: list[str]
    safe: bool


class RecommendationsResponse(BaseModel):
    # Echo the filters that produced these, for the "why" panel + transparency.
    dietary_preference: str
    excluded_allergens: list[str]
    considered_conditions: list[str]
    total_candidates: int
    safe_candidates: int
    recommendations: list[RecommendationOut]
