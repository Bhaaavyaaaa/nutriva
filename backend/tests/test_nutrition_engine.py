"""
Phase 3 engine tests: nutrition targets + recommendation safety.

The allergy hard-filter test is the most important test in the project - a
peanut-allergic user must NEVER be recommended a peanut food.
"""

from __future__ import annotations

from app.engines import nutrition_engine
from app.engines.food_repository import load_foods
from app.engines.recommendation_engine import (
    RemainingNeeds,
    allergy_filter,
    diet_filter,
    recommend,
)


# --- Targets -----------------------------------------------------------------
def test_bmr_matches_mifflin_st_jeor_for_men():
    # 10*80 + 6.25*180 - 5*30 + 5 = 1780
    assert nutrition_engine.calculate_bmr("male", 80, 180, 30) == 1780


def test_targets_are_sensible_and_ordered():
    t = nutrition_engine.calculate_targets(
        sex="male", weight_kg=80, height_cm=180, age=30,
        activity_level="moderate", goal="maintain", conditions=[],
    )
    # TDEE = 1780 * 1.55 = 2759
    assert t.tdee == 2759
    assert t.calories == 2759           # maintain -> no delta
    assert 90 <= t.protein_g <= 130     # ~1.4 g/kg * 80
    assert t.water_ml >= 2600           # 33ml*80 + 500 activity
    assert t.fiber_g > 0


def test_weight_loss_applies_deficit_and_more_protein():
    maintain = nutrition_engine.calculate_targets(
        sex="female", weight_kg=65, height_cm=165, age=28,
        activity_level="light", goal="maintain", conditions=[],
    )
    lose = nutrition_engine.calculate_targets(
        sex="female", weight_kg=65, height_cm=165, age=28,
        activity_level="light", goal="lose", conditions=[],
    )
    assert lose.calories < maintain.calories
    assert lose.protein_g > maintain.protein_g  # 1.6 vs 1.2 g/kg


def test_anemia_raises_protein_slightly():
    base = nutrition_engine.calculate_targets(
        sex="male", weight_kg=70, height_cm=175, age=25,
        activity_level="moderate", goal="maintain", conditions=[],
    )
    anemic = nutrition_engine.calculate_targets(
        sex="male", weight_kg=70, height_cm=175, age=25,
        activity_level="moderate", goal="maintain", conditions=["anemia"],
    )
    assert anemic.protein_g >= base.protein_g


# --- Allergy hard-filter (THE critical safety guarantee) ---------------------
def test_peanut_allergy_excludes_all_peanut_foods():
    foods = load_foods()
    filtered = allergy_filter(foods, ["peanuts"])
    assert any("peanuts" in f.allergens for f in foods)          # dataset has them
    assert all("peanuts" not in f.allergens for f in filtered)   # none survive


def test_recommendations_never_contain_an_allergen():
    recs = recommend(
        allergies=["peanuts", "milk"],
        dietary_preference="non_vegetarian",
        conditions=[],
        needs=RemainingNeeds(protein_g=120, calories=2200, fiber_g=30),
        limit=8,
    )
    for r in recs:
        assert "peanuts" not in r.food.allergens
        assert "milk" not in r.food.allergens


def test_multiple_allergies_all_excluded():
    foods = load_foods()
    filtered = allergy_filter(foods, ["milk", "wheat_gluten", "fish"])
    for f in filtered:
        assert not ({"milk", "wheat_gluten", "fish"} & set(f.allergens))


# --- Dietary filter ----------------------------------------------------------
def test_vegetarian_excludes_meat_and_fish():
    foods = load_foods()
    veg = diet_filter(foods, "vegetarian")
    assert all(f.dietary_type in {"vegan", "veg"} for f in veg)
    assert not any(f.dietary_type == "nonveg" for f in veg)


def test_vegan_excludes_dairy_and_egg():
    foods = load_foods()
    vegan = diet_filter(foods, "vegan")
    assert all(f.dietary_type == "vegan" for f in vegan)


# --- Condition scoring shapes the ranking ------------------------------------
def test_anemia_surfaces_iron_rich_foods_near_the_top():
    recs = recommend(
        allergies=[],
        dietary_preference="vegetarian",
        conditions=["anemia"],
        needs=RemainingNeeds(protein_g=100, calories=2000, fiber_g=30),
        limit=10,
    )
    top_tags = {tag for r in recs[:6] for tag in r.food.tags}
    assert "high_iron" in top_tags


def test_diabetes_keeps_high_sugar_foods_out_of_top_picks():
    recs = recommend(
        allergies=[],
        dietary_preference="vegetarian",
        conditions=["diabetes"],
        needs=RemainingNeeds(protein_g=100, calories=2000, fiber_g=30),
        limit=8,
    )
    assert not any("high_sugar" in r.food.tags for r in recs)
