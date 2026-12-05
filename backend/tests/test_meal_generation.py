"""
V2 meal-generation + gluten safety tests.

The CRITICAL gluten test (spec §8, §38): a gluten-allergic user must never be
shown bread or chapati, and a generated meal must contain neither - even when
those items are in their pantry.
"""

from __future__ import annotations

from app.engines.food_repository import load_foods
from app.engines.meal_generator import GenerationInput, generate_plan
from app.engines.recommendation_engine import (
    allergy_filter,
    diet_filter,
    dislikes_filter,
)


def _pool(allergies, diet="vegetarian", dislikes=None):
    pool = allergy_filter(load_foods(), allergies)
    pool = diet_filter(pool, diet)
    pool = dislikes_filter(pool, dislikes or [])
    return pool


# --- CRITICAL gluten test --------------------------------------------------- #
def test_gluten_allergy_blocks_bread_and_chapati_in_pool():
    pool = _pool(["wheat_gluten"])
    names = {f.name.lower() for f in pool}
    # The real safety property: no food carrying the wheat_gluten allergen.
    assert all("wheat_gluten" not in f.allergens for f in pool)
    # The specific wheat items are gone...
    assert not any("bread" in n for n in names)
    assert "roti / chapati (whole wheat)" not in names
    # ...but a naturally gluten-free "bajra roti" is correctly still allowed.
    assert any("bajra" in n for n in names)
    # Safe staples remain available.
    assert any("rice" in n for n in names)
    assert any("dal" in n for n in names)
    assert any("soybean" in n or "soya" in n or "tofu" in n for n in names)


def test_generated_meal_never_contains_gluten_even_if_in_pantry():
    pool = _pool(["wheat_gluten"])
    # Pantry deliberately contains gluten foods (by id) - must still be excluded,
    # because the safe pool the generator sees already removed them.
    gluten_ids = {f.id for f in load_foods() if "wheat_gluten" in f.allergens}
    gi = GenerationInput(
        safe_pool=pool, conditions=[], pantry_food_ids=gluten_ids,
        daily_calories=2200, daily_protein=120, meal_count=4, seed=1,
    )
    plan = generate_plan(gi)
    all_ids = {it.food.id for meal in plan for it in meal.items}
    assert not (all_ids & gluten_ids)
    for meal in plan:
        for it in meal.items:
            assert "wheat_gluten" not in it.food.allergens


def test_generated_plan_has_meals_and_quantities():
    pool = _pool([])
    gi = GenerationInput(
        safe_pool=pool, conditions=["anemia"], pantry_food_ids=set(),
        daily_calories=2000, daily_protein=100, meal_count=4, seed=2,
    )
    plan = generate_plan(gi)
    assert len(plan) == 4
    for meal in plan:
        assert meal.items
        for it in meal.items:
            assert it.servings > 0


def test_pantry_first_prefers_pantry_foods():
    pool = _pool([])
    # Put a specific safe food in the pantry and check it tends to appear.
    rice = next(f for f in pool if f.name == "Cooked brown rice")
    gi = GenerationInput(
        safe_pool=pool, conditions=[], pantry_food_ids={rice.id},
        daily_calories=2000, daily_protein=100, meal_count=4, seed=3,
    )
    plan = generate_plan(gi)
    used = {it.food.id for meal in plan for it in meal.items}
    assert rice.id in used


def test_vegan_plan_has_no_dairy_or_egg():
    pool = _pool([], diet="vegan")
    gi = GenerationInput(
        safe_pool=pool, conditions=[], pantry_food_ids=set(),
        daily_calories=2000, daily_protein=90, meal_count=3, seed=4,
    )
    plan = generate_plan(gi)
    for meal in plan:
        for it in meal.items:
            assert it.food.dietary_type == "vegan"


def test_dislikes_are_excluded():
    pool = _pool([], dislikes=["paneer"])
    assert not any("paneer" in f.name.lower() for f in pool)
