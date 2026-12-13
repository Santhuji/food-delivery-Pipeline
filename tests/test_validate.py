"""Tests for the dataset-level ETL validation."""

from __future__ import annotations

import pandas as pd
import pytest

from src.validate import validate_data


def _small_dataset() -> dict[str, pd.DataFrame]:
    return {
        "customers": pd.DataFrame({"customer_id": [1, 2], "customer_name": ["A", "B"]}),
        "products": pd.DataFrame(
            {
                "product_id": [1, 2],
                "product_name": ["P1", "P2"],
                "brand": ["B1", "B2"],
                "product_type": ["C1", "C2"],
            }
        ),
        "orders": pd.DataFrame(
            {
                "order_id": [1, 2],
                "order_datetime": pd.to_datetime(["2025-01-01", "2025-12-01"]),
                "customer_id": [1, 2],
                "delivery_area": ["A", "B"],
                "order_status": ["delivered", "returned"],
            }
        ),
        "order_items": pd.DataFrame(
            {
                "order_item_id": [1, 2],
                "order_id": [1, 2],
                "product_id": [1, 2],
                "quantity": [1, 2],
                "unit_selling_price": [10.0, 20.0],
                "discount_amount": [0.0, 0.0],
                "refund_amount": [0.0, 5.0],
                "unit_product_cost": [5.0, 10.0],
            }
        ),
    }


def test_validate_rejects_missing_columns() -> None:
    data = _small_dataset()
    data["orders"] = data["orders"].drop(columns=["customer_id"])

    with pytest.raises(ValueError, match="orders is missing columns"):
        validate_data(data)


def test_validate_reports_duplicate_primary_keys() -> None:
    data = _small_dataset()
    data["orders"].loc[1, "order_id"] = 1

    with pytest.raises(ValueError, match="orders.order_id is unique"):
        validate_data(data)


def test_validate_reports_unsupported_status() -> None:
    data = _small_dataset()
    data["orders"].loc[1, "order_status"] = "lost"

    with pytest.raises(ValueError, match="orders.order_status is supported"):
        validate_data(data)


def test_validate_reports_missing_datetimes_without_crashing() -> None:
    data = _small_dataset()
    data["orders"]["order_datetime"] = pd.NaT

    with pytest.raises(ValueError, match="orders.order_datetime"):
        validate_data(data)
