"""Tests for order total calculations."""

from __future__ import annotations

from backend.orders import line_total, order_total


def test_line_total_rounds_currency() -> None:
    assert line_total(19.99, 3) == 59.97


def test_order_total_sums_lines() -> None:
    assert order_total([(10.0, 2), (5.5, 1)]) == 25.5
