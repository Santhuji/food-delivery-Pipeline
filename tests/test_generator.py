"""Tests for the synthetic data generator."""

from __future__ import annotations

import numpy as np
import pandas as pd

from src.generate_data import (
    VARIANTS,
    build_customers,
    build_orders,
    build_product_variants,
    build_refund_history,
)


def test_product_variants_are_normalized_pack_sizes() -> None:
    products = [
        {
            "product_id": 1,
            "product_name": "P1",
            "brand": "B1",
            "product_type": "C1",
            "unit_selling_price": 100,
            "unit_product_cost": 40,
        }
    ]
    variants = pd.DataFrame(build_product_variants(products))

    assert len(variants) == len(VARIANTS)
    assert variants["quantity_grams"].tolist() == [500, 1000, 2000]
    assert variants["variant_name"].tolist() == ["500 g", "1 kg", "2 kg"]


def test_customers_have_addresses() -> None:
    customers = build_customers()
    assert "customer_address" in customers
    assert customers["customer_address"].notna().all()


def test_refund_history_has_one_row_per_returned_item() -> None:
    orders = pd.DataFrame(
        {
            "order_id": [1, 2],
            "order_datetime": ["2025-01-01 10:00:00"] * 2,
            "order_status": ["returned", "delivered"],
        }
    )
    items = pd.DataFrame(
        {
            "order_item_id": [1, 2],
            "order_id": [1, 2],
            "refund_amount": [25.0, 0.0],
        }
    )
    history = build_refund_history(orders, items)

    assert len(history) == 1
    assert history.loc[0, "order_item_id"] == 1
    assert history["refund_amount"].item() == 25.0


def test_orders_include_web_source_column() -> None:
    products = [
        {
            "product_id": 1,
            "product_name": "P1",
            "brand": "B1",
            "product_type": "C1",
            "unit_selling_price": 100,
            "unit_product_cost": 40,
        }
    ]
    variants = build_product_variants(products)
    orders, _items = build_orders(variants, np.random.default_rng(1))
    assert set(orders["order_source"]) == {"etl"}


def test_generator_is_reproducible() -> None:
    first = build_customers()
    second = build_customers()
    pd.testing.assert_frame_equal(first, second)
    assert isinstance(np.random.default_rng(42), np.random.Generator)
