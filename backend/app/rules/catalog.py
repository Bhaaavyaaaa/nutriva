"""
Catalogs: the fixed option sets NUTRIVA understands.

These are the single source of truth for valid keys. Backend validation checks
against them and the frontend renders them (via GET /catalog), so the two never
drift. Conditions and allergens are dictionaries so new entries are a one-line
addition here - the "configurable rules" requirement (spec §6, §12).

Keys are stable machine identifiers (stored in the DB); labels are display text.
"""

from __future__ import annotations

# --- Basics ---
SEXES: dict[str, str] = {
    "male": "Male",
    "female": "Female",
    "other": "Other / prefer not to say",
}

# Biological sex is used for the BMR formula (Phase 3). "other" falls back to an
# average of the male/female constants - documented where it's used.

GOALS: dict[str, str] = {
    "maintain": "Maintain weight",
    "lose": "Lose weight",
    "gain": "Gain weight",
    "build_muscle": "Build muscle",
    "consistency": "Improve nutrition",
    "support_condition": "Support a health condition",
}

ACTIVITY_LEVELS: dict[str, str] = {
    "sedentary": "Sedentary - little or no exercise",
    "light": "Lightly active - 1-3 days/week",
    "moderate": "Moderately active - 3-5 days/week",
    "active": "Active - 6-7 days/week",
    "very_active": "Very active - hard exercise or physical job",
}

DIETARY_PREFERENCES: dict[str, str] = {
    "vegetarian": "Vegetarian",
    "non_vegetarian": "Non-vegetarian",
    "vegan": "Vegan",
    "eggetarian": "Eggetarian",
    "pescatarian": "Pescatarian",
}

# --- Cuisines & concerns (V2 onboarding) ---
CUISINES: dict[str, str] = {
    "north_indian": "North Indian",
    "south_indian": "South Indian",
    "indian_mixed": "Indian (mixed)",
    "continental": "Continental",
    "no_preference": "No preference",
}

CONCERNS: dict[str, str] = {
    "low_energy": "Low energy",
    "protein_needs": "Meeting protein needs",
    "irregular_meals": "Irregular meals",
    "portion_control": "Portion control",
    "limited_time": "Limited cooking time",
    "limited_budget": "Limited food budget",
    "other": "Something else",
}

WORK_PATTERNS: dict[str, str] = {
    "desk": "Desk / mostly seated",
    "field": "On my feet / physical",
    "mixed": "Mixed",
    "student": "Student",
}

# --- The four supported conditions (spec §6). Add a line to support more. ---
CONDITIONS: dict[str, str] = {
    "diabetes": "Diabetes",
    "hypertension": "Hypertension",
    "high_cholesterol": "High cholesterol",
    "anemia": "Iron deficiency / anemia",
}

# --- Allergens (spec §7 - extensible). ---
ALLERGENS: dict[str, str] = {
    "peanuts": "Peanuts",
    "tree_nuts": "Tree nuts",
    "milk": "Milk / dairy",
    "eggs": "Egg",
    "soy": "Soy",
    "wheat_gluten": "Gluten / wheat",
    "shellfish": "Shellfish",
    "fish": "Fish",
    "sesame": "Sesame",
}


def as_options(mapping: dict[str, str]) -> list[dict[str, str]]:
    """Shape a catalog dict into [{key,label}] for the API/frontend."""
    return [{"key": k, "label": v} for k, v in mapping.items()]
