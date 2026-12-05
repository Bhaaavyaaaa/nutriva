"""Tracking, dashboard, insights, and demo-seed API tests."""

from __future__ import annotations

from tests.conftest import register

PROFILE = {
    "age": 30, "sex": "male", "height_cm": 175, "weight_kg": 72,
    "goal": "maintain", "activity_level": "moderate",
    "dietary_preference": "non_vegetarian",
    "conditions": [], "allergies": ["peanuts"],
}


def _onboarded(client, email="t@example.com"):
    headers = {"Authorization": f"Bearer {register(client, email=email).json()['access_token']}"}
    client.put("/api/profile", json=PROFILE, headers=headers)
    return headers


def _first_food_id(client, headers):
    return client.get("/api/nutrition/foods", headers=headers).json()[0]["id"]


def test_log_food_updates_dashboard(client):
    headers = _onboarded(client)
    before = client.get("/api/dashboard", headers=headers).json()
    fid = _first_food_id(client, headers)
    client.post("/api/food-log", json={"food_id": fid, "servings": 2, "meal": "lunch"}, headers=headers)
    after = client.get("/api/dashboard", headers=headers).json()

    protein_before = next(n for n in before["nutrients"] if n["key"] == "protein")["consumed"]
    protein_after = next(n for n in after["nutrients"] if n["key"] == "protein")["consumed"]
    assert protein_after > protein_before
    assert after["meals_logged"] >= 1


def test_water_log_counts_but_is_never_boosted(client):
    headers = _onboarded(client)
    client.post("/api/water-log", json={"amount_ml": 500}, headers=headers)
    dash = client.get("/api/dashboard", headers=headers).json()
    assert dash["water"]["consumed"] == 500
    # Water must never receive a recovery boost.
    assert dash["water"]["recovery_boost"] == 0


def test_food_log_can_be_deleted(client):
    headers = _onboarded(client)
    fid = _first_food_id(client, headers)
    log_id = client.post(
        "/api/food-log", json={"food_id": fid, "meal": "snack"}, headers=headers
    ).json()["id"]
    assert client.delete(f"/api/food-log/{log_id}", headers=headers).status_code == 204
    assert client.get("/api/food-log", headers=headers).json() == []


def test_dashboard_requires_profile(client):
    headers = {"Authorization": f"Bearer {register(client).json()['access_token']}"}
    assert client.get("/api/dashboard", headers=headers).status_code == 409


def test_demo_seed_creates_history_recovery_and_patterns(client):
    headers = _onboarded(client, email="seed@example.com")
    resp = client.post("/api/demo/seed", headers=headers)
    assert resp.status_code == 200

    insights = client.get("/api/insights", headers=headers).json()
    assert insights["tracked_days"] >= 4
    # The seed deliberately creates a protein gap -> recovery + a pattern.
    assert insights["active_recovery"], "expected an active recovery event"
    keys = {p["key"] for p in insights["patterns"]}
    assert "protein_gap" in keys


def test_tracking_is_isolated_between_users(client):
    ha = _onboarded(client, email="ua@example.com")
    hb = _onboarded(client, email="ub@example.com")
    fid = _first_food_id(client, ha)
    client.post("/api/food-log", json={"food_id": fid, "meal": "lunch"}, headers=ha)
    # B sees none of A's logs.
    assert client.get("/api/food-log", headers=hb).json() == []
