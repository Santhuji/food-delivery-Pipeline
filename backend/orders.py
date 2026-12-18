"""Pure helpers for order calculations."""

from __future__ import annotations


def line_total(unit_price: float, quantity: int) -> float:
    """Return a rounded line amount before discounts or refunds."""
    return round(unit_price * quantity, 2)


def order_total(unit_prices: list[tuple[float, int]]) -> float:
    """Return the rounded total for ``(unit_price, quantity)`` pairs."""
    return round(sum(line_total(price, qty) for price, qty in unit_prices), 2)
