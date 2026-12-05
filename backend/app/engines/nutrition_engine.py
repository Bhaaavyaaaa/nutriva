"""
Nutrition Intelligence Engine - target calculation (spec §10, §46).

Pure functions: profile in, targets out. No DB, no I/O -> trivially testable.

Flow: BMR (Mifflin-St Jeor) -> TDEE (x activity) -> goal delta -> calorie target
      -> protein (g/kg + activity bonus, condition factor)
      -> carbs/fat from remaining calories
      -> fibre (per 1000 kcal, condition factor)
      -> hydration (ml/kg + activity bonus)
"""

from __future__ import annotations

from dataclasses import dataclass

from app.rules import nutrition_config as cfg
from app.rules.conditions import target_factors


@dataclass(frozen=True)
class NutritionTargets:
    calories: int
    protein_g: int
    carbs_g: int
    fat_g: int
    fiber_g: int
    water_ml: int
    # Transparency for the UI / viva: how each headline number was derived.
    bmr: int
    tdee: int
    rationale: dict[str, str]


def calculate_bmr(sex: str, weight_kg: float, height_cm: float, age: int) -> float:
    constant = cfg.BMR_SEX_CONSTANT.get(sex, cfg.BMR_SEX_CONSTANT["other"])
    return 10 * weight_kg + 6.25 * height_cm - 5 * age + constant


def calculate_targets(
    *,
    sex: str,
    weight_kg: float,
    height_cm: float,
    age: int,
    activity_level: str,
    goal: str,
    conditions: list[str],
) -> NutritionTargets:
    bmr = calculate_bmr(sex, weight_kg, height_cm, age)
    activity_mult = cfg.ACTIVITY_MULTIPLIER.get(activity_level, 1.2)
    tdee = bmr * activity_mult

    calories = tdee + cfg.GOAL_CALORIE_DELTA.get(goal, 0)
    calories = max(cfg.MIN_CALORIES, calories)

    # Protein
    protein_f, fiber_f = target_factors(conditions)
    per_kg = cfg.PROTEIN_G_PER_KG.get(goal, 1.2)
    per_kg += cfg.PROTEIN_ACTIVITY_BONUS_G_PER_KG.get(activity_level, 0.0)
    protein_g = weight_kg * per_kg * protein_f
    protein_kcal = protein_g * cfg.KCAL_PER_G["protein"]

    # Carbs + fat from the remaining calories
    remaining = max(0.0, calories - protein_kcal)
    carb_kcal = remaining * cfg.CARB_FRACTION_OF_REMAINDER
    fat_kcal = remaining - carb_kcal
    carbs_g = carb_kcal / cfg.KCAL_PER_G["carb"]
    fat_g = fat_kcal / cfg.KCAL_PER_G["fat"]

    # Fibre
    fiber_g = (calories / 1000.0) * cfg.FIBER_G_PER_1000_KCAL * fiber_f

    # Hydration
    water_ml = weight_kg * cfg.HYDRATION_ML_PER_KG
    water_ml += cfg.HYDRATION_ACTIVITY_BONUS_ML.get(activity_level, 0)

    rationale = {
        "calories": (
            f"BMR {round(bmr)} kcal x {activity_mult} activity "
            f"= TDEE {round(tdee)}, {_delta_text(goal)} for your goal."
        ),
        "protein": (
            f"{round(per_kg, 2)} g/kg x {weight_kg:g} kg"
            + (f", +{int((protein_f-1)*100)}% for your conditions" if protein_f > 1 else "")
            + "."
        ),
        "fiber": (
            f"{cfg.FIBER_G_PER_1000_KCAL} g per 1000 kcal"
            + (f", +{int((fiber_f-1)*100)}% for your conditions" if fiber_f > 1 else "")
            + "."
        ),
        "water": f"{cfg.HYDRATION_ML_PER_KG} ml/kg plus an activity allowance.",
    }

    return NutritionTargets(
        calories=int(round(calories)),
        protein_g=int(round(protein_g)),
        carbs_g=int(round(carbs_g)),
        fat_g=int(round(fat_g)),
        fiber_g=int(round(fiber_g)),
        water_ml=int(round(water_ml / 50.0) * 50),  # round to nearest 50 ml
        bmr=int(round(bmr)),
        tdee=int(round(tdee)),
        rationale=rationale,
    )


def _delta_text(goal: str) -> str:
    delta = cfg.GOAL_CALORIE_DELTA.get(goal, 0)
    if delta == 0:
        return "held at maintenance"
    if delta < 0:
        return f"{delta} kcal"
    return f"+{delta} kcal"
