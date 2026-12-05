"""Regression tests for bugs found in final integration testing.

Each test pins one fix so it cannot silently come back.
"""

from __future__ import annotations

import datetime as dt

from app.core.config import Settings
from app.engines.food_repository import load_foods
from app.engines.habit_engine import detect_patterns
from app.services.pantry_service import _match_food_id
from tests.conftest import register

PROFILE = {
    "age": 30, "sex": "female", "height_cm": 160, "weight_kg": 58,
    "goal": "maintain", "activity_level": "light",
    "dietary_preference": "vegetarian",
    "conditions": [], "allergies": ["wheat_gluten"],
    "meals_per_day": 4, "cuisine": "indian_mixed",
}
FOODS = {f.id: f for f in load_foods()}


def _onboarded(client, email="fix@example.com", profile=PROFILE):
    token = register(client, email=email).json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    assert client.put("/api/profile", json=profile, headers=headers).status_code == 200
    return headers


def _plan(client, h):
    r = client.post("/api/meal-plan/generate", json={"meal_count": 4}, headers=h)
    assert r.status_code == 201
    return r.json()


# --- Pantry matching ----------------------------------------------------------- #
def test_pantry_matches_whole_words_not_substrings():
    assert FOODS[_match_food_id("oil")].name == "Olive oil"      # was "Boiled egg"
    assert FOODS[_match_food_id("eggs")].name == "Boiled egg"    # plural used to fail
    assert FOODS[_match_food_id("tomatoes")].name == "Tomato"
    assert FOODS[_match_food_id("basmati rice")].name == "Cooked white rice"
    assert _match_food_id("xyz") is None


# --- Meal plan ----------------------------------------------------------------- #
def test_regenerate_replaces_plan_without_leftover_meals(client):
    h = _onboarded(client)
    for _ in range(3):
        plan = _plan(client, h)
    assert len(plan["meals"]) == 4
    assert len(client.get("/api/meal-plan", headers=h).json()["meals"]) == 4


def test_no_empty_meals_and_calories_stay_near_target(client):
    h = _onboarded(client)
    plan = _plan(client, h)
    assert all(m["items"] for m in plan["meals"])
    ratio = plan["day_totals"]["calories"] / plan["targets"]["calories"]
    assert 0.8 <= ratio <= 1.25


def test_plan_never_contains_fried_or_sugary_foods(client):
    h = _onboarded(client)
    plan = _plan(client, h)
    for m in plan["meals"]:
        for i in m["items"]:
            tags = set(FOODS[i["food_id"]].tags)
            assert not tags & {"fried", "high_sugar"}, i["food_name"]


def test_swap_applies_exactly_the_previewed_portions(client):
    h = _onboarded(client)
    meal = _plan(client, h)["meals"][0]
    opt = client.get(f"/api/meal-plan/meals/{meal['id']}/swap-options", headers=h).json()[0]
    body = [{"food_id": i["food_id"], "servings": i["servings"]} for i in opt["items"]]
    applied = client.post(f"/api/meal-plan/meals/{meal['id']}/swap", json=body, headers=h).json()
    assert applied["totals"]["calories"] == opt["totals"]["calories"]


def test_swap_with_an_unsafe_food_is_refused_entirely(client):
    h = _onboarded(client)
    meal = _plan(client, h)["meals"][0]
    before = [i["food_id"] for i in meal["items"]]
    # f010 = white bread (gluten) for a gluten-allergic user
    r = client.post(f"/api/meal-plan/meals/{meal['id']}/swap", json=["f010", "f001"], headers=h)
    assert r.status_code == 400
    after = client.get("/api/meal-plan", headers=h).json()["meals"][0]
    assert [i["food_id"] for i in after["items"]] == before


def test_oats_are_treated_as_gluten():
    assert "wheat_gluten" in FOODS["f005"].allergens


def test_vegetarian_dairy_dishes_carry_milk_allergen():
    for f in FOODS.values():
        if f.dietary_type == "veg":
            assert "milk" in f.allergens, f.name


# --- Input validation ---------------------------------------------------------- #
def test_negative_and_absurd_inputs_are_rejected(client):
    h = _onboarded(client)
    assert client.post("/api/food-log", json={"food_id": "f001", "servings": -3}, headers=h).status_code == 422
    assert client.post("/api/food-log", json={"food_id": "f001", "meal": "brunch"}, headers=h).status_code == 422
    assert client.post("/api/water-log", json={"amount_ml": -500}, headers=h).status_code == 422
    assert client.post("/api/water-log", json={"amount_ml": 90000}, headers=h).status_code == 422
    assert client.post("/api/pantry", json={"name": "rice", "quantity": -1}, headers=h).status_code == 422
    meal = _plan(client, h)["meals"][0]
    item = meal["items"][0]["id"]
    r = client.patch(f"/api/meal-plan/meals/{meal['id']}/items/{item}", json={"servings": 0}, headers=h)
    assert r.status_code == 422


# --- Adaptive loop: tracking reshapes the plan --------------------------------- #
def test_recovery_boost_raises_the_plan_protein_target(client):
    h = _onboarded(client)
    base = client.get("/api/nutrition/targets", headers=h).json()["protein_g"]
    # Yesterday: logged only a little -> large protein deficit -> recovery today.
    yesterday = (dt.date.today() - dt.timedelta(days=1)).isoformat()
    client.post("/api/food-log", json={"food_id": "f001", "meal": "lunch", "log_date": yesterday}, headers=h)
    client.get("/api/dashboard", headers=h)  # runs the recovery step
    plan = _plan(client, h)
    assert plan["targets"]["protein"] > base
    assert any("Adaptive Recovery" in a for a in plan["adaptations"])


def test_habit_engine_counts_meals_not_items(client):
    h = _onboarded(client)
    today = dt.date.today()
    for back in (1, 2):
        day = (today - dt.timedelta(days=back)).isoformat()
        for meal in ("breakfast", "lunch", "dinner"):
            for fid in ("f001", "f015", "f044"):  # 3 items per meal
                client.post("/api/food-log", json={"food_id": fid, "meal": meal, "log_date": day}, headers=h)
    keys = [p["key"] for p in client.get("/api/insights", headers=h).json()["patterns"]]
    assert "skipped_meals" not in keys  # 3 meals/day is not "skipping"


def test_demo_seed_creates_a_protein_gap_but_not_a_huge_calorie_gap(client):
    h = _onboarded(client, email="demo@example.com")
    assert client.post("/api/demo/seed", headers=h).status_code == 200
    ins = client.get("/api/insights", headers=h).json()
    assert "protein_gap" in [p["key"] for p in ins["patterns"]]
    cal = [r for r in ins["active_recovery"] if r["nutrient"] == "calories"]
    assert all(r["deficit"] < 500 for r in cal)
    assert len(client.get("/api/meal-plan", headers=h).json()["meals"]) == 4


# --- Configuration ------------------------------------------------------------- #
def test_gemini_key_is_read_without_prefix(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    assert Settings().ai_enabled


def test_postgres_url_gets_psycopg_driver(monkeypatch):
    monkeypatch.setenv("NUTRIVA_DATABASE_URL", "postgres://u:p@host:5432/db")
    assert Settings().database_url == "postgresql+psycopg://u:p@host:5432/db"


def test_habit_engine_ignores_single_day():
    assert detect_patterns([]) == []
