"""
Nutrition calculation constants (spec §10).

Every number the Nutrition Intelligence Engine uses lives here, documented, so a
reviewer can see and change assumptions in one place. These are transparent
PROTOTYPE heuristics for demonstration - not medically prescribed values.
"""

from __future__ import annotations

# --- Mifflin-St Jeor BMR (kcal/day) ---
#   men:   10*kg + 6.25*cm - 5*age + 5
#   women: 10*kg + 6.25*cm - 5*age - 161
# "other" uses the average of the two sex constants (+5 and -161 -> -78).
BMR_SEX_CONSTANT: dict[str, float] = {
    "male": 5.0,
    "female": -161.0,
    "other": -78.0,
}

# --- Activity multiplier -> Total Daily Energy Expenditure (TDEE) ---
ACTIVITY_MULTIPLIER: dict[str, float] = {
    "sedentary": 1.2,
    "light": 1.375,
    "moderate": 1.55,
    "active": 1.725,
    "very_active": 1.9,
}

# --- Goal adjustment applied to TDEE ---
# A modest, safe deficit/surplus for a prototype. "consistency" keeps maintenance.
GOAL_CALORIE_DELTA: dict[str, int] = {
    "maintain": 0,
    "lose": -400,
    "gain": +300,
    "build_muscle": +250,
    "consistency": 0,
    "support_condition": 0,
}

# A floor so a large deficit never drops below a sensible prototype minimum.
MIN_CALORIES = 1200

# --- Protein target: grams per kg bodyweight, by goal ---
# Higher on a deficit (preserve muscle) and for gain; moderate otherwise.
PROTEIN_G_PER_KG: dict[str, float] = {
    "maintain": 1.2,
    "lose": 1.6,
    "gain": 1.6,
    "build_muscle": 1.8,
    "consistency": 1.2,
    "support_condition": 1.2,
}

# Extra protein for more active people (added to the per-kg figure).
PROTEIN_ACTIVITY_BONUS_G_PER_KG: dict[str, float] = {
    "sedentary": 0.0,
    "light": 0.1,
    "moderate": 0.2,
    "active": 0.3,
    "very_active": 0.4,
}

# --- Macro split for the REMAINING calories after protein is set ---
# Of the non-protein calories: this fraction to carbs, the rest to fat.
CARB_FRACTION_OF_REMAINDER = 0.55
# kcal per gram
KCAL_PER_G = {"protein": 4, "carb": 4, "fat": 9}

# --- Fibre target (grams) - simple per-1000-kcal heuristic ---
FIBER_G_PER_1000_KCAL = 14

# --- Hydration (ml/day) = ml per kg + activity bonus ---
HYDRATION_ML_PER_KG = 33
HYDRATION_ACTIVITY_BONUS_ML: dict[str, int] = {
    "sedentary": 0,
    "light": 250,
    "moderate": 500,
    "active": 750,
    "very_active": 1000,
}
