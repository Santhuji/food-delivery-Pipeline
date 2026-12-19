"""Tests for backend password hashing and token helpers."""

from __future__ import annotations

from backend.auth import (
    create_token,
    hash_password,
    normalize_username,
    password_is_strong,
    verify_password,
    verify_token,
)


def test_password_hash_round_trip() -> None:
    stored = hash_password("123456")
    assert stored != "123456"
    assert verify_password("123456", stored)
    assert not verify_password("wrong", stored)


def test_token_round_trip() -> None:
    token = create_token(42)
    payload = verify_token(token)
    assert payload is not None
    assert (payload.user_id, payload.role) == (42, "customer")
    assert verify_token(token + "tampered") is None


def test_token_preserves_admin_role() -> None:
    payload = verify_token(create_token(7, "admin"))
    assert payload is not None
    assert payload.role == "admin"


def test_username_is_normalized() -> None:
    assert normalize_username("  StoreOwner  ") == "storeowner"


def test_password_strength_rules() -> None:
    assert password_is_strong("Fresh2026")
    assert not password_is_strong("short1")
    assert not password_is_strong("lettersonly")
    assert not password_is_strong("12345678")
