"""Tests for the dataset-level ETL validation."""

from __future__ import annotations

import pandas as pd
import pytest

from src.validate import validate_data


def _small_dataset() -> dict[str, pd.DataFrame]:
    return {
        "customers": pd.DataFrame(
            {
                "customer_id": [1],
                "customer_name": ["Customer 001"],
                "customer_address": ["1 Test Road"],
            }
        ),
        "products": pd.DataFrame(
            {
                "product_id": [1],
                "product_name": ["Product 1"],
                "brand": ["Brand 1"],
                "product_type": ["Category 1"],
            }
        ),
        "product_variants": pd.DataFrame(
            {
                "variant_id": [1],
                "product_id": [1],
                "variant_name": ["1 kg"],
                "quantity_grams": [1000],
                "unit_selling_price": [10.0],
                "unit_product_cost": [4.0],
            }
        ),
        "delivery_agents": pd.DataFrame(
            {"delivery_id": [1], "delivery_name": ["Agent 01"]}
        ),
        "price_history": pd.DataFrame(
            {
                "price_id": [1],
                "customer_id": [1],
                "variant_id": [1],
                "unit_selling_price": [10.0],
                "effective_from": pd.to_datetime(["2025-01-01"]),
                "effective_to": pd.to_datetime([pd.NaT]),
            }
        ),
        "orders": pd.DataFrame(
            {
                "order_id": [1],
                "order_datetime": pd.to_datetime(["2025-01-01"]),
                "customer_id": [1],
                "delivery_area": ["Area 1"],
                "delivery_id": [1],
                "order_status": ["delivered"],
                "order_source": ["etl"],
            }
        ),
        "order_items": pd.DataFrame(
            {
                "order_item_id": [1],
                "order_id": [1],
                "product_id": [1],
                "variant_id": [1],
                "quantity": [2],
                "unit_selling_price": [10.0],
                "discount_amount": [1.0],
                "refund_amount": [0.0],
                "unit_product_cost": [4.0],
            }
        ),
        "order_status_history": pd.DataFrame(
            {
                "status_id": [1],
                "order_id": [1],
                "order_status": ["placed"],
                "changed_at": pd.to_datetime(["2025-01-01"]),
            }
        ),
        "refund_history": pd.DataFrame(
            {
                "refund_id": [1],
                "order_item_id": [1],
                "refund_amount": [0.0],
                "refund_date": pd.to_datetime(["2025-01-01"]),
                "reason": ["none"],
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
    data["orders"] = pd.concat(
        [data["orders"], data["orders"]], ignore_index=True
    )
    with pytest.raises(ValueError, match="orders.order_id is unique"):
        validate_data(data)


def test_validate_reports_unsupported_status() -> None:
    data = _small_dataset()
    data["orders"].loc[0, "order_status"] = "lost"
    with pytest.raises(ValueError, match="orders.order_status is supported"):
        validate_data(data)


def test_validate_rejects_unsupported_order_source() -> None:
    data = _small_dataset()
    data["orders"].loc[0, "order_source"] = "unknown"
    with pytest.raises(ValueError, match="order_source is supported"):
        validate_data(data)


def test_validate_reports_missing_datetimes_without_crashing() -> None:
    data = _small_dataset()
    data["orders"]["order_datetime"] = pd.NaT
    with pytest.raises(ValueError, match="orders.order_datetime"):
        validate_data(data)


def test_validate_rejects_refund_above_gross() -> None:
    data = _small_dataset()
    data["order_items"].loc[0, "refund_amount"] = 100.0
    with pytest.raises(ValueError, match="refund does not exceed gross"):
        validate_data(data)


def test_validate_rejects_variant_from_another_product() -> None:
    data = _small_dataset()
    data["order_items"].loc[0, "product_id"] = 2
    with pytest.raises(ValueError, match="variant matches product"):
        validate_data(data)


def test_validate_rejects_unsupported_history_status() -> None:
    data = _small_dataset()
    data["order_status_history"].loc[0, "order_status"] = "lost"
    with pytest.raises(ValueError, match="history.order_status is supported"):
        validate_data(data)
