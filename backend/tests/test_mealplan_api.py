"""V2 API tests: pantry CRUD, meal-plan generate/customize/swap/shopping."""

from __future__ import annotations

from tests.conftest import register

PROFILE = {
    "age": 30, "sex": "male", "height_cm": 175, "weight_kg": 72,
    "goal": "build_muscle", "activity_level": "moderate",
    "dietary_preference": "vegetarian",
    "conditions": ["anemia"], "allergies": ["wheat_gluten"],
    "meals_per_day": 4, "cuisine": "indian_mixed",
}


def _onboarded(client, email="v2@example.com"):
    headers = {"Authorization": f"Bearer {register(client, email=email).json()['access_token']}"}
    client.put("/api/profile", json=PROFILE, headers=headers)
    return headers


# --- Pantry ----------------------------------------------------------------- #
def test_pantry_crud_and_matching(client):
    h = _onboarded(client)
    r = client.post("/api/pantry", json={"name": "Cooked toor dal", "quantity": 400, "unit": "g"}, headers=h)
    assert r.status_code == 201
    assert r.json()["matched"] is True   # linked to a dataset food

    item_id = r.json()["id"]
    upd = client.put(f"/api/pantry/{item_id}", json={"quantity": 500}, headers=h)
    assert upd.json()["quantity"] == 500

    assert len(client.get("/api/pantry", headers=h).json()) == 1
    assert client.delete(f"/api/pantry/{item_id}", headers=h).status_code == 204
    assert client.get("/api/pantry", headers=h).json() == []


def test_pantry_is_isolated(client):
    ha = _onboarded(client, email="pa@example.com")
    hb = _onboarded(client, email="pb@example.com")
    client.post("/api/pantry", json={"name": "Rice"}, headers=ha)
    assert client.get("/api/pantry", headers=hb).json() == []


# --- Meal plan -------------------------------------------------------------- #
def test_generate_plan_excludes_gluten_even_from_pantry(client):
    h = _onboarded(client)
    # Pantry has gluten items.
    client.post("/api/pantry", json={"name": "Whole wheat bread", "quantity": 8, "unit": "slices"}, headers=h)
    client.post("/api/pantry", json={"name": "Roti / chapati (whole wheat)", "quantity": 6, "unit": "pieces"}, headers=h)
    client.post("/api/pantry", json={"name": "Cooked toor dal", "quantity": 400, "unit": "g"}, headers=h)

    plan = client.post("/api/meal-plan/generate", json={"meal_count": 4, "days": 1, "pantry_first": True}, headers=h).json()
    assert plan["meals"]
    for meal in plan["meals"]:
        for item in meal["items"]:
            n = item["food_name"].lower()
            # Wheat bread and wheat chapati must never appear (gluten-free
            # bajra roti would be fine, so we check the specific wheat items).
            assert "bread" not in n
            assert "chapati (whole wheat)" not in n


def test_quantity_update_recomputes_totals(client):
    h = _onboarded(client)
    plan = client.post("/api/meal-plan/generate", json={"meal_count": 3}, headers=h).json()
    meal = plan["meals"][0]
    item = meal["items"][0]
    before = meal["totals"]["protein"]

    updated = client.patch(
        f"/api/meal-plan/meals/{meal['id']}/items/{item['id']}",
        json={"servings": item["servings"] + 1}, headers=h,
    ).json()
    assert updated["totals"]["protein"] > before   # more servings -> more protein


def test_swap_returns_safe_alternatives(client):
    h = _onboarded(client)
    plan = client.post("/api/meal-plan/generate", json={"meal_count": 4}, headers=h).json()
    meal = plan["meals"][0]
    opts = client.get(f"/api/meal-plan/meals/{meal['id']}/swap-options", headers=h).json()
    assert isinstance(opts, list)
    for opt in opts:
        for item in opt["items"]:
            n = item["food_name"].lower()
            assert "bread" not in n and "chapati (whole wheat)" not in n   # still safe


def test_shopping_list_splits_have_vs_buy(client):
    h = _onboarded(client)
    client.post("/api/pantry", json={"name": "Cooked toor dal", "quantity": 400, "unit": "g"}, headers=h)
    client.post("/api/meal-plan/generate", json={"meal_count": 4, "pantry_first": True}, headers=h)
    sl = client.get("/api/meal-plan/shopping-list", headers=h).json()
    assert "already_have" in sl and "need_to_buy" in sl
    # Something should need buying.
    assert sl["need_to_buy"]


def test_meal_plan_requires_profile(client):
    h = {"Authorization": f"Bearer {register(client, email='np@example.com').json()['access_token']}"}
    assert client.post("/api/meal-plan/generate", json={}, headers=h).status_code == 409
