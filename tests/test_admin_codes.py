"""Tests for one-time admin login handoff codes."""

from __future__ import annotations

from backend.admin_codes import AdminCodeStore


def test_code_is_single_use() -> None:
    store = AdminCodeStore(ttl_seconds=60)
    code = store.create(7, "admin")

    first = store.consume(code)
    second = store.consume(code)

    assert first is not None
    assert (first.user_id, first.role) == (7, "admin")
    assert second is None


def test_unknown_code_is_rejected() -> None:
    assert AdminCodeStore().consume("not-a-real-code") is None


def test_expired_code_is_rejected() -> None:
    store = AdminCodeStore(ttl_seconds=-1)
    code = store.create(7, "admin")

    assert store.consume(code) is None
