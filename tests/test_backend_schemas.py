"""Tests for the ordering API request validation."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from backend.schemas import LoginRequest, RegisterRequest


def test_login_username_is_normalized() -> None:
    payload = LoginRequest(username="  ALICE ", password="123456")
    assert payload.username == "alice"


def test_register_request_is_normalized() -> None:
    payload = RegisterRequest(
        username="  Store.Owner ",
        full_name="  Store Owner  ",
        password="Fresh2026",
        confirm_password="Fresh2026",
    )
    assert payload.username == "store.owner"
    assert payload.full_name == "Store Owner"


def test_register_rejects_mismatched_passwords() -> None:
    with pytest.raises(ValidationError, match="Passwords do not match"):
        RegisterRequest(
            username="storeowner",
            full_name="Store Owner",
            password="Fresh2026",
            confirm_password="Fresh2027",
        )


def test_register_rejects_weak_passwords() -> None:
    with pytest.raises(ValidationError, match="at least 8 characters"):
        RegisterRequest(
            username="storeowner",
            full_name="Store Owner",
            password="abcdefgh",
            confirm_password="abcdefgh",
        )
