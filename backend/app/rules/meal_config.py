"""
Meal-plan configuration (V2).

Defines meal structures (which "roles" each meal is built from) and how the
day's calories split across meals. All numbers live here so the generator has
no magic constants.
"""

from __future__ import annotations

# Role = the slot a food fills in a meal. The generator picks one food per role.
# Roles map to food classification in the meal generator.
MEAL_TEMPLATES: dict[str, list[str]] = {
    "breakfast": ["protein", "staple", "fruit"],
    "lunch": ["protein", "staple", "veg"],
    "snack": ["snack", "fruit"],
    "dinner": ["protein", "staple", "veg"],
}

# Approximate time labels shown in the UI.
MEAL_TIMES: dict[str, str] = {
    "breakfast": "8:00 AM",
    "lunch": "1:00 PM",
    "snack": "5:00 PM",
    "dinner": "8:00 PM",
}

# Calorie share of the day per meal, keyed by how many meals the user wants.
CALORIE_SPLIT: dict[int, dict[str, float]] = {
    2: {"breakfast": 0.45, "dinner": 0.55},
    3: {"breakfast": 0.30, "lunch": 0.35, "dinner": 0.35},
    4: {"breakfast": 0.25, "lunch": 0.30, "snack": 0.15, "dinner": 0.30},
}

# Servings are clamped to sensible bounds and rounded to this step.
MIN_SERVINGS = 0.5
MAX_SERVINGS = 3.0
SERVING_STEP = 0.5


def meals_for_count(meal_count: int) -> list[str]:
    split = CALORIE_SPLIT.get(meal_count, CALORIE_SPLIT[3])
    # Preserve a natural order.
    order = ["breakfast", "lunch", "snack", "dinner"]
    return [m for m in order if m in split]
