"""Profile + onboarding flow tests, including validation and isolation."""

from __future__ import annotations

from tests.conftest import register


def _auth(client, email="p@example.com"):
    token = register(client, email=email).json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


VALID_PAYLOAD = {
    "age": 30,
    "sex": "male",
    "height_cm": 175,
    "weight_kg": 72,
    "goal": "maintain",
    "activity_level": "moderate",
    "dietary_preference": "vegetarian",
    "meals_per_day": 3,
    "sleep_hours": 7,
    "water_baseline_ml": 2000,
    "work_pattern": "desk",
    "conditions": ["diabetes", "anemia"],
    "allergies": ["peanuts", "milk"],
    "health_notes": "Prefers home-cooked meals.",
}


def test_catalog_lists_four_conditions_and_allergens(client):
    body = client.get("/api/catalog", headers=_auth(client)).json()
    condition_keys = {c["key"] for c in body["conditions"]}
    assert condition_keys == {"diabetes", "hypertension", "high_cholesterol", "anemia"}
    assert len(body["allergens"]) >= 8


def test_profile_missing_before_onboarding(client):
    assert client.get("/api/profile", headers=_auth(client)).status_code == 404


def test_upsert_creates_profile_and_completes_onboarding(client):
    headers = _auth(client)
    put = client.put("/api/profile", json=VALID_PAYLOAD, headers=headers)
    assert put.status_code == 200
    body = put.json()
    assert body["onboarding_complete"] is True
    assert body["conditions"] == ["anemia", "diabetes"]  # sorted
    assert body["allergies"] == ["milk", "peanuts"]

    # /me now reflects completion
    me = client.get("/api/auth/me", headers=headers).json()
    assert me["onboarding_complete"] is True


def test_upsert_is_idempotent_and_replaces_sets(client):
    headers = _auth(client)
    client.put("/api/profile", json=VALID_PAYLOAD, headers=headers)
    updated = {**VALID_PAYLOAD, "conditions": ["hypertension"], "allergies": []}
    body = client.put("/api/profile", json=updated, headers=headers).json()
    assert body["conditions"] == ["hypertension"]
    assert body["allergies"] == []  # cleared, not appended


def test_invalid_condition_key_rejected(client):
    headers = _auth(client)
    bad = {**VALID_PAYLOAD, "conditions": ["asthma"]}  # not supported
    assert client.put("/api/profile", json=bad, headers=headers).status_code == 422


def test_invalid_allergen_and_out_of_range_rejected(client):
    headers = _auth(client)
    assert (
        client.put(
            "/api/profile", json={**VALID_PAYLOAD, "allergies": ["gold"]}, headers=headers
        ).status_code
        == 422
    )
    assert (
        client.put(
            "/api/profile", json={**VALID_PAYLOAD, "age": 500}, headers=headers
        ).status_code
        == 422
    )


def test_profiles_are_isolated_between_users(client):
    h_a = _auth(client, email="a@x.com")
    h_b = _auth(client, email="b@x.com")
    client.put("/api/profile", json={**VALID_PAYLOAD, "weight_kg": 60}, headers=h_a)
    client.put("/api/profile", json={**VALID_PAYLOAD, "weight_kg": 90}, headers=h_b)

    a = client.get("/api/profile", headers=h_a).json()
    b = client.get("/api/profile", headers=h_b).json()
    assert a["weight_kg"] == 60
    assert b["weight_kg"] == 90  # B never sees A's data
