"""Tests for the dashboard SQL filter builder."""

from __future__ import annotations

from datetime import date

from dashboard.queries import _where


def test_where_uses_a_half_open_end_date_for_indexes() -> None:
    where, params = _where(
        date(2026, 1, 1),
        date(2026, 1, 31),
        ["Dairy"],
        ["FreshFarm"],
    )

    assert "order_datetime >= :start_date" in where
    assert "order_datetime < :end_date" in where
    assert params["end_date"] == date(2026, 2, 1)
    assert params["categories"] == ["Dairy"]
    assert params["brands"] == ["FreshFarm"]


def test_where_empty_filter_returns_no_rows() -> None:
    where, params = _where(categories=[], brands=[])

    assert "FALSE" in where
    assert "categories" not in params
    assert "brands" not in params
