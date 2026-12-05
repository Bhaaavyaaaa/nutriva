"""API-level tests for the nutrition endpoints."""

from __future__ import annotations

from tests.conftest import register

PROFILE = {
    "age": 30, "sex": "male", "height_cm": 175, "weight_kg": 72,
    "goal": "maintain", "activity_level": "moderate",
    "dietary_preference": "vegetarian",
    "conditions": ["anemia"], "allergies": ["peanuts"],
}


def _onboarded(client, email="n@example.com"):
    headers = {"Authorization": f"Bearer {register(client, email=email).json()['access_token']}"}
    client.put("/api/profile", json=PROFILE, headers=headers)
    return headers


def test_targets_require_profile(client):
    headers = {"Authorization": f"Bearer {register(client).json()['access_token']}"}
    assert client.get("/api/nutrition/targets", headers=headers).status_code == 409


def test_targets_endpoint_returns_numbers(client):
    headers = _onboarded(client)
    body = client.get("/api/nutrition/targets", headers=headers).json()
    assert body["calories"] > 0 and body["protein_g"] > 0
    assert "protein" in body["rationale"]


def test_recommendations_are_safe_and_diet_compatible(client):
    headers = _onboarded(client)
    body = client.get("/api/nutrition/recommendations", headers=headers).json()
    assert body["safe_candidates"] < body["total_candidates"]  # peanuts removed
    assert body["recommendations"]
    for r in body["recommendations"]:
        assert "peanuts" not in r["food"]["allergens"]
        assert r["food"]["dietary_type"] in {"vegan", "veg"}  # vegetarian
        assert r["safe"] is True
