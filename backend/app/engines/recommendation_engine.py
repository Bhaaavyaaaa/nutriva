"""
Meal Recommendation Engine (spec §12, §14).

Pipeline - order matters and is deliberate:

  1. ALLERGY HARD-FILTER   (safety, non-negotiable, runs first)
  2. DIETARY hard-filter   (veg/vegan/egg compatibility)
  3. CONDITION scoring     (favour/caution tags -> score)
  4. NUTRITIONAL FIT       (how well a food closes the *remaining* gap)
  5. RANK and explain

Steps 1-2 are HARD filters: an unsafe or incompatible food can never appear,
regardless of how well it scores. Only steps 3-4 are soft ranking. This is the
core guarantee: a peanut-allergic user is never shown a peanut food.

Every recommendation carries human-readable `reasons`, so the UI can answer
"why this?" without an LLM.
"""

from __future__ import annotations

from dataclasses import dataclass

from app.engines.food_repository import Food, load_foods
from app.rules.conditions import combined_favor_caution

# Which food dietary_type values are allowed for each user preference.
_DIET_ALLOWED: dict[str, set[str]] = {
    "vegan": {"vegan"},
    "vegetarian": {"vegan", "veg"},
    "eggetarian": {"vegan", "veg", "egg"},
    "non_vegetarian": {"vegan", "veg", "egg", "nonveg"},
}


@dataclass
class Recommendation:
    food: Food
    score: float
    reasons: list[str]
    safe: bool = True  # always True by construction (kept for API clarity)


@dataclass(frozen=True)
class RemainingNeeds:
    """What's still needed today. In Phase 3 (no tracking yet) this equals the
    full targets; Phase 5 feeds real remaining amounts in."""

    protein_g: float
    calories: float
    fiber_g: float


def allergy_filter(foods: list[Food], allergies: list[str]) -> list[Food]:
    """HARD safety filter. Excludes any food listing a user allergen."""
    allergens = set(allergies)
    if not allergens:
        return list(foods)
    return [f for f in foods if not (set(f.allergens) & allergens)]


def _is_seafood(food: Food) -> bool:
    return bool({"fish", "shellfish"} & set(food.allergens)) or "omega3" in food.tags


def diet_filter(foods: list[Food], dietary_preference: str) -> list[Food]:
    # Pescatarian: vegetarian foods PLUS seafood (but not other meat).
    if dietary_preference == "pescatarian":
        veg = _DIET_ALLOWED["eggetarian"]
        return [
            f for f in foods
            if f.dietary_type in veg or (f.dietary_type == "nonveg" and _is_seafood(f))
        ]
    allowed = _DIET_ALLOWED.get(dietary_preference, _DIET_ALLOWED["non_vegetarian"])
    return [f for f in foods if f.dietary_type in allowed]


def dislikes_filter(foods: list[Food], dislikes: list[str]) -> list[Food]:
    """Soft-preference hard-exclusion: drop foods whose name matches a dislike.
    (Dislikes are user preference, not safety, but excluding them is simplest.)"""
    if not dislikes:
        return list(foods)
    terms = [d.strip().lower() for d in dislikes if d.strip()]
    return [f for f in foods if not any(t in f.name.lower() for t in terms)]


def _score_food(
    food: Food,
    needs: RemainingNeeds,
    favor: set[str],
    caution: set[str],
) -> tuple[float, list[str]]:
    reasons: list[str] = []
    score = 0.0

    # --- Nutritional fit: reward foods that help close the biggest gaps ---
    # Protein-per-serving relative to remaining protein need.
    if needs.protein_g > 0 and food.protein >= 8:
        score += min(food.protein / needs.protein_g, 1.0) * 40
        reasons.append(f"{food.protein:g} g protein per serving")
    if needs.fiber_g > 0 and food.fiber >= 4:
        score += min(food.fiber / needs.fiber_g, 1.0) * 20
        reasons.append(f"{food.fiber:g} g fibre")

    # Energy efficiency: gentle reward for protein-dense, not calorie-bomb foods.
    if food.calories > 0:
        protein_density = food.protein / (food.calories / 100.0)
        score += min(protein_density, 5.0) * 2

    # --- Condition scoring ---
    matched_favor = favor & set(food.tags)
    matched_caution = caution & set(food.tags)
    if matched_favor:
        score += 12 * len(matched_favor)
        reasons.append("supports your health profile (" + ", ".join(sorted(matched_favor)) + ")")
    if matched_caution:
        score -= 15 * len(matched_caution)
        reasons.append("flagged: " + ", ".join(sorted(matched_caution)))

    return score, reasons


def recommend(
    *,
    allergies: list[str],
    dietary_preference: str,
    conditions: list[str],
    needs: RemainingNeeds,
    limit: int = 8,
    foods: list[Food] | None = None,
) -> list[Recommendation]:
    pool = foods if foods is not None else load_foods()

    # 1 + 2: hard filters (safety, then diet)
    pool = allergy_filter(pool, allergies)
    pool = diet_filter(pool, dietary_preference)

    # 3 + 4: score
    favor, caution = combined_favor_caution(conditions)
    scored: list[Recommendation] = []
    for food in pool:
        score, reasons = _score_food(food, needs, favor, caution)
        scored.append(Recommendation(food=food, score=round(score, 1), reasons=reasons))

    # 5: rank. Drop clearly-flagged (negative) items from the top suggestions.
    scored.sort(key=lambda r: r.score, reverse=True)
    positive = [r for r in scored if r.score > 0]
    return (positive or scored)[:limit]
