"""Unit tests for password hashing and JWT helpers (no DB needed)."""

from __future__ import annotations

from app.core.security import (
    create_access_token,
    decode_access_token,
    hash_password,
    verify_password,
)


def test_password_hash_is_not_plaintext_and_verifies():
    hashed = hash_password("strongpass1")
    assert hashed != "strongpass1"          # never stored in the clear
    assert hashed.startswith("$2")          # bcrypt marker
    assert verify_password("strongpass1", hashed) is True
    assert verify_password("wrongpass", hashed) is False


def test_hashes_are_salted_uniquely():
    # Same password, two hashes -> different digests (random per-password salt).
    assert hash_password("samepass123") != hash_password("samepass123")


def test_verify_handles_malformed_hash_without_raising():
    assert verify_password("anything", "not-a-real-hash") is False


def test_access_token_round_trip():
    token = create_access_token(42)
    payload = decode_access_token(token)
    assert payload is not None
    assert payload["sub"] == "42"
    assert payload["type"] == "access"


def test_tampered_token_is_rejected():
    token = create_access_token(1)
    assert decode_access_token(token + "tamper") is None
