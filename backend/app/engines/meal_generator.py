"""
Meal Generation Engine (V2, spec §15-19).

Builds an actual meal plan with real quantities from the user's SAFE food pool.

Order of constraints (spec §16): SAFETY -> HEALTH -> DIET -> PREFERENCES ->
TARGETS -> PANTRY -> OPTIMIZATION. Safety/diet/dislikes are applied by the
caller (via the shared hard-filters) so the pool handed here is already safe;
this engine then does condition-aware, pantry-aware, target-driven selection.

Deterministic: no AI decides food choice. AI (elsewhere) may only phrase the
result. Every meal carries `reasons` so the UI can answer "why this?".
"""

from __future__ import annotations

import random
from dataclasses import dataclass, field

from app.engines.food_repository import Food
from app.rules import meal_config as mc
from app.rules.conditions import combined_favor_caution


@dataclass
class PlannedItem:
    food: Food
    servings: float
    from_pantry: bool

    @property
    def calories(self) -> float:
        return round(self.food.calories * self.servings, 1)

    @property
    def protein(self) -> float:
        return round(self.food.protein * self.servings, 1)

    @property
    def carbs(self) -> float:
        return round(self.food.carbohydrates * self.servings, 1)

    @property
    def fat(self) -> float:
        return round(self.food.fat * self.servings, 1)

    @property
    def fiber(self) -> float:
        return round(self.food.fiber * self.servings, 1)


@dataclass
class PlannedMeal:
    meal_type: str
    time: str
    name: str
    items: list[PlannedItem] = field(default_factory=list)
    reasons: list[str] = field(default_factory=list)

    def totals(self) -> dict[str, float]:
        return {
            "calories": round(sum(i.calories for i in self.items), 1),
            "protein": round(sum(i.protein for i in self.items), 1),
            "carbs": round(sum(i.carbs for i in self.items), 1),
            "fat": round(sum(i.fat for i in self.items), 1),
            "fiber": round(sum(i.fiber for i in self.items), 1),
        }


# --- Food role classification --------------------------------------------- #
def is_indulgent(food: Food) -> bool:
    """Fried or sugary foods (samosa, jalebi, cola, pizza...). They can be
    logged in the tracker, but the planner never builds a meal around them."""
    tags = set(food.tags)
    return bool(tags & {"fried", "high_sugar"}) or {"refined_carb", "high_sodium"} <= tags


def _role_of(food: Food) -> set[str]:
    roles: set[str] = set()
    tags = set(food.tags)
    if is_indulgent(food):
        return roles
    if food.protein >= 12 or (tags & {"high_protein", "legume", "dairy"} and food.protein >= 6):
        roles.add("protein")
    if tags & {"staple", "whole_grain", "refined_carb"}:
        roles.add("staple")
    if tags & {"vegetable", "leafy_green"} and "staple" not in tags:
        roles.add("veg")  # potato is a staple, not the meal's vegetable
    if "fruit" in tags:
        roles.add("fruit")
    # Snacks are light, non-meat items: nuts/seeds, fruit, or small dairy /
    # legume / egg servings (not a plate of biryani or a chicken curry).
    light = food.calories <= 200 and "staple" not in tags and food.dietary_type != "nonveg"
    if tags & {"nuts_seeds", "fruit"} or (
        light and (tags & {"dairy", "legume"} or food.protein >= 6)
    ):
        roles.add("snack")
    if "beverage" in tags:
        roles.add("beverage")
    return roles


def _round_servings(s: float) -> float:
    s = max(mc.MIN_SERVINGS, min(mc.MAX_SERVINGS, s))
    return round(s / mc.SERVING_STEP) * mc.SERVING_STEP


@dataclass
class GenerationInput:
    safe_pool: list[Food]          # already allergy + diet + dislikes filtered
    conditions: list[str]
    pantry_food_ids: set[str]
    daily_calories: float
    daily_protein: float
    meal_count: int
    seed: int = 0
    focus_protein: bool = False    # set by Habit Learning (recurring protein gap)


def _pick_for_role(
    role: str, pool: list[Food], favor: set[str], caution: set[str],
    pantry_ids: set[str], used_ids: set[str], rng: random.Random,
    focus_protein: bool = False,
) -> Food | None:
    candidates = [
        f for f in pool
        if role in _role_of(f) and "beverage" not in _role_of(f) and f.id not in used_ids
    ]
    if not candidates:
        return None

    roles_cache = {f.id: _role_of(f) for f in candidates}

    def score(f: Food) -> float:
        s = 0.0
        flagged = caution & set(f.tags)
        if f.id in pantry_ids:
            # Pantry-first, but HEALTH comes before PANTRY in the constraint
            # order: a pantry item your conditions caution against only gets
            # a small nudge, so it can't outrank a better-suited food.
            s += 5 if flagged else 100
        s += 10 * len(favor & set(f.tags))
        s -= 20 * len(flagged)
        if role == "protein":
            # protein role prefers protein density (doubled on a protein gap)
            s += f.protein * (2 if focus_protein else 1)
        if role == "staple":
            # Prefer TRUE staples (rice/roti/oats) over protein-heavy dishes,
            # so the meal doesn't stack protein/fibre and overshoot targets.
            if "protein" in roles_cache[f.id]:
                s -= 30
            if {"staple", "whole_grain"} & set(f.tags):
                s += 15
        s += rng.random()                 # tie-break / variety
        return s

    return max(candidates, key=score)


def _meal_name(items: list[PlannedItem]) -> str:
    if not items:
        return "Meal"
    names = [i.food.name for i in items]
    return " + ".join(names[:3])


def generate_meal(
    meal_type: str, meal_cal: float, meal_protein: float, gi: GenerationInput,
    favor: set[str], caution: set[str], used_ids: set[str], rng: random.Random,
) -> PlannedMeal:
    template = mc.MEAL_TEMPLATES.get(meal_type, ["protein", "staple"])
    meal = PlannedMeal(meal_type=meal_type, time=mc.MEAL_TIMES.get(meal_type, ""), name="")
    picked: list[Food] = []

    for role in template:
        food = _pick_for_role(
            role, gi.safe_pool, favor, caution, gi.pantry_food_ids, used_ids, rng,
            focus_protein=gi.focus_protein,
        )
        if food:
            picked.append(food)
            used_ids.add(food.id)

    if not picked:
        return meal  # empty -> caller handles the "no safe meal" state

    # --- size the servings toward the meal's calorie + protein sub-targets ---
    protein_food = next((f for f in picked if "protein" in _role_of(f)), None)
    for food in picked:
        if food is protein_food and food.protein > 0:
            servings = meal_protein / food.protein
        else:
            servings = 1.0
        item = PlannedItem(
            food=food, servings=_round_servings(servings),
            from_pantry=food.id in gi.pantry_food_ids,
        )
        meal.items.append(item)

    # Nudge the staple to help close the remaining calorie gap.
    current_cal = meal.totals()["calories"]
    staple_item = next((i for i in meal.items if "staple" in _role_of(i.food)), None)
    if staple_item and staple_item.food.calories > 0 and current_cal < meal_cal:
        extra = (meal_cal - current_cal) / staple_item.food.calories
        staple_item.servings = _round_servings(staple_item.servings + extra)

    # Meals with no staple (e.g. a snack) are scaled up as a whole if they
    # fall well short of their calorie share.
    total = meal.totals()["calories"]
    if staple_item is None and 0 < total < meal_cal * 0.85:
        factor = meal_cal / total
        for item in meal.items:
            if item.food is not protein_food:
                item.servings = _round_servings(item.servings * factor)

    # Trim if the meal overshoots its calorie share (>10%): shrink the
    # non-protein items in half-serving steps, never below the minimum.
    def _over() -> bool:
        return meal.totals()["calories"] > meal_cal * 1.10

    for item in sorted(
        (i for i in meal.items if i.food is not protein_food),
        key=lambda i: i.food.calories, reverse=True,
    ):
        while _over() and item.servings - mc.SERVING_STEP >= mc.MIN_SERVINGS:
            item.servings = round(item.servings - mc.SERVING_STEP, 2)

    meal.name = _meal_name(meal.items)

    # Reasons ("why this?")
    pantry_used = [i.food.name for i in meal.items if i.from_pantry]
    if pantry_used:
        meal.reasons.append("Uses what you have: " + ", ".join(pantry_used))
    matched = favor & {t for i in meal.items for t in i.food.tags}
    if matched:
        meal.reasons.append("Chosen to support your profile (" + ", ".join(sorted(matched)) + ")")
    if protein_food:
        meal.reasons.append(f"{protein_food.name} anchors the protein for this meal")
    if gi.focus_protein and protein_food:
        meal.reasons.append("Protein-dense pick: your recent days show a recurring protein gap")
    return meal


def generate_plan(gi: GenerationInput) -> list[PlannedMeal]:
    rng = random.Random(gi.seed)
    favor, caution = combined_favor_caution(gi.conditions)
    split = mc.CALORIE_SPLIT.get(gi.meal_count, mc.CALORIE_SPLIT[3])
    used_ids: set[str] = set()
    meals: list[PlannedMeal] = []
    for meal_type in mc.meals_for_count(gi.meal_count):
        frac = split[meal_type]
        meal = generate_meal(
            meal_type, gi.daily_calories * frac, gi.daily_protein * frac,
            gi, favor, caution, used_ids, rng,
        )
        meals.append(meal)
    return meals


def swap_alternatives(
    meal: PlannedMeal, gi: GenerationInput, exclude_food_ids: set[str], count: int = 3
) -> list[PlannedMeal]:
    """Generate a few safe alternative versions of a meal with a different anchor."""
    favor, caution = combined_favor_caution(gi.conditions)
    alternatives: list[PlannedMeal] = []
    used = set(exclude_food_ids)
    for i in range(count):
        rng = random.Random(gi.seed + 100 + i)
        frac = mc.CALORIE_SPLIT.get(gi.meal_count, mc.CALORIE_SPLIT[3]).get(meal.meal_type, 0.3)
        alt = generate_meal(
            meal.meal_type, gi.daily_calories * frac, gi.daily_protein * frac,
            gi, favor, caution, set(used), rng,
        )
        if alt.items:
            alternatives.append(alt)
            # push variety: avoid repeating the same anchor
            anchor = next((it.food.id for it in alt.items if "protein" in _role_of(it.food)), None)
            if anchor:
                used.add(anchor)
    return alternatives
