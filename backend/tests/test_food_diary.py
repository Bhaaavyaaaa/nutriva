"""Food diary: portion sizes, any-day history, recent foods, favourites, copy meal."""

from __future__ import annotations

import datetime as dt

from tests.conftest import register

PROFILE = {
    "age": 28, "sex": "male", "height_cm": 175, "weight_kg": 70,
    "goal": "maintain", "activity_level": "moderate",
    "dietary_preference": "vegetarian", "conditions": [], "allergies": ["peanuts"],
}
TODAY = dt.date.today()
YESTERDAY = TODAY - dt.timedelta(days=1)


def _user(client, email="diary@example.com"):
    h = {"Authorization": f"Bearer {register(client, email=email).json()['access_token']}"}
    client.put("/api/profile", json=PROFILE, headers=h)
    return h


def _log(client, h, food_id="f015", servings=1.0, meal="lunch", day=None):
    body = {"food_id": food_id, "servings": servings, "meal": meal}
    if day:
        body["log_date"] = day.isoformat()
    r = client.post("/api/food-log", json=body, headers=h)
    assert r.status_code == 201, r.text
    return r.json()


def test_portion_size_scales_nutrition(client):
    h = _user(client)
    one = _log(client, h, servings=1)
    half = _log(client, h, servings=0.5)
    assert half["calories"] == round(one["calories"] / 2, 1)


def test_editing_portion_recomputes_totals(client):
    h = _user(client)
    e = _log(client, h, servings=1)
    r = client.patch(f"/api/food-log/{e['id']}", json={"servings": 2, "meal": "dinner"}, headers=h).json()
    assert r["servings"] == 2 and r["meal"] == "dinner"
    assert r["protein"] == round(e["protein"] * 2, 1)


def test_past_day_can_be_filled_in_and_viewed(client):
    h = _user(client)
    _log(client, h, day=YESTERDAY)
    client.post("/api/water-log", json={"amount_ml": 750, "log_date": YESTERDAY.isoformat()}, headers=h)
    logs = client.get(f"/api/food-log?date={YESTERDAY}", headers=h).json()
    assert len(logs) == 1
    assert client.get("/api/food-log", headers=h).json() == []   # today untouched
    s = client.get(f"/api/day-summary?date={YESTERDAY}", headers=h).json()
    assert s["water"]["consumed"] == 750
    assert next(n for n in s["nutrients"] if n["key"] == "protein")["consumed"] > 0


def test_future_dates_are_rejected(client):
    h = _user(client)
    tomorrow = (TODAY + dt.timedelta(days=1)).isoformat()
    r = client.post("/api/food-log", json={"food_id": "f015", "log_date": tomorrow}, headers=h)
    assert r.status_code == 422
    r = client.post("/api/water-log", json={"amount_ml": 200, "log_date": tomorrow}, headers=h)
    assert r.status_code == 422


def test_water_entries_can_be_listed_and_removed(client):
    h = _user(client)
    w = client.post("/api/water-log", json={"amount_ml": 250}, headers=h).json()
    assert [x["amount_ml"] for x in client.get("/api/water-log", headers=h).json()] == [250]
    assert client.delete(f"/api/water-log/{w['id']}", headers=h).status_code == 204
    assert client.get("/api/water-log", headers=h).json() == []


def test_recent_foods_most_recent_first_with_usual_portion(client):
    h = _user(client)
    _log(client, h, food_id="f015", servings=1.5, day=YESTERDAY)
    _log(client, h, food_id="f044", servings=1)
    recent = client.get("/api/food-log/recent", headers=h).json()
    assert [r["food"]["id"] for r in recent] == ["f044", "f015"]
    assert recent[1]["last_servings"] == 1.5


def test_favourites_toggle_and_block_unsafe_foods(client):
    h = _user(client)
    assert client.put("/api/favorites/f015", headers=h).status_code == 204
    assert client.put("/api/favorites/f015", headers=h).status_code == 204  # idempotent
    assert client.get("/api/favorites", headers=h).json() == ["f015"]
    # f070 = peanuts (user is allergic) -> refused
    assert client.put("/api/favorites/f070", headers=h).status_code == 400
    # f036 = chicken (user is vegetarian) -> refused
    assert client.put("/api/favorites/f036", headers=h).status_code == 400
    assert client.delete("/api/favorites/f015", headers=h).status_code == 204
    assert client.get("/api/favorites", headers=h).json() == []


def test_copy_yesterdays_meal(client):
    h = _user(client)
    _log(client, h, food_id="f005", meal="breakfast", day=YESTERDAY)
    _log(client, h, food_id="f059", meal="breakfast", day=YESTERDAY)
    _log(client, h, food_id="f015", meal="lunch", day=YESTERDAY)
    r = client.post("/api/food-log/copy", json={
        "from_date": YESTERDAY.isoformat(), "to_date": TODAY.isoformat(), "meal": "breakfast",
    }, headers=h)
    assert r.status_code == 201
    assert sorted(e["food_id"] for e in r.json()["created"]) == ["f005", "f059"]
    assert len(client.get("/api/food-log", headers=h).json()) == 2   # lunch not copied


def test_shortcuts_never_bring_back_a_food_that_became_unsafe(client):
    h = _user(client)
    _log(client, h, food_id="f024", meal="dinner", day=YESTERDAY)   # paneer (milk)
    client.put("/api/favorites/f024", headers=h)
    # The user now declares a milk allergy.
    client.put("/api/profile", json={**PROFILE, "allergies": ["peanuts", "milk"]}, headers=h)
    assert client.get("/api/favorites", headers=h).json() == []
    assert all(r["food"]["id"] != "f024" for r in client.get("/api/food-log/recent", headers=h).json())
    r = client.post("/api/food-log/copy", json={
        "from_date": YESTERDAY.isoformat(), "to_date": TODAY.isoformat(),
    }, headers=h).json()
    assert r["created"] == [] and r["skipped"] == 1


def test_diary_is_private(client):
    ha = _user(client, "a@example.com")
    hb = _user(client, "b@example.com")
    e = _log(client, ha)
    assert client.patch(f"/api/food-log/{e['id']}", json={"servings": 3}, headers=hb).status_code == 404
    w = client.post("/api/water-log", json={"amount_ml": 300}, headers=ha).json()
    assert client.delete(f"/api/water-log/{w['id']}", headers=hb).status_code == 404


def test_logging_in_grams_converts_to_servings(client):
    h = _user(client)
    # f015 toor dal: 1 cup = 200 g, 200 kcal
    e = client.post("/api/food-log", json={"food_id": "f015", "grams": 150, "meal": "lunch"}, headers=h).json()
    assert e["servings"] == 0.75 and e["grams"] == 150 and e["calories"] == 150.0
    r = client.patch(f"/api/food-log/{e['id']}", json={"grams": 300}, headers=h).json()
    assert r["servings"] == 1.5 and r["calories"] == 300.0
    # absurd amounts are refused
    assert client.post("/api/food-log", json={"food_id": "f003", "grams": 2900}, headers=h).status_code == 422


def test_foods_expose_serving_weight(client):
    h = _user(client)
    dal = next(f for f in client.get("/api/nutrition/foods", headers=h).json() if f["id"] == "f015")
    assert dal["serving_grams"] == 200
