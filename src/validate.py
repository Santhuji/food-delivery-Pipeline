"""Dataset validation for the ETL pipeline.

Validation is deliberately separate from transformation: a failure must stop
the pipeline before the load step truncates any database table.
"""

from __future__ import annotations

import logging
from collections.abc import Mapping

import pandas as pd

from src.config import (
    ALLOWED_ORDER_STATUSES,
    MONEY_COLUMNS,
    NUMERIC_COLUMNS,
    PRIMARY_KEYS,
    TABLE_COLUMNS,
)

LOGGER = logging.getLogger(__name__)

# Minimum volumes keep the dashboard's period comparisons meaningful. The
# original script hard-coded these values inline; naming them makes a change
# visible and testable.
MIN_ORDER_ITEMS = 5000
MIN_MONTHS_OF_DATA = 12
MIN_PRODUCTS = 30
MIN_CUSTOMERS = 100
MIN_BRANDS = 5
MIN_CATEGORIES = 5


def _month_span(orders: pd.DataFrame) -> int:
    """Return the inclusive number of calendar months covered by orders."""
    dates = pd.to_datetime(orders["order_datetime"])

    if dates.empty or dates.isna().all():
        return 0

    return (dates.max().to_period("M") - dates.min().to_period("M")).n + 1


def validate_data(data: Mapping[str, pd.DataFrame]) -> None:
    """Raise ``ValueError`` if any dataset-level check fails.

    Checks cover required columns, primary keys, referential integrity,
    numeric domains and the minimum volume/coverage the dashboard needs.
    """
    for table, columns in TABLE_COLUMNS.items():
        missing = set(columns) - set(data[table].columns)
        if missing:
            raise ValueError(f"{table} is missing columns: {sorted(missing)}")

    checks: dict[str, bool] = {}

    for table, key in PRIMARY_KEYS.items():
        frame = data[table]
        checks[f"{table}.{key} has no missing values"] = frame[key].notna().all()
        checks[f"{table}.{key} is unique"] = frame[key].is_unique

    for table, columns in NUMERIC_COLUMNS.items():
        for column in columns:
            checks[f"{table}.{column} has no missing values"] = (
                data[table][column].notna().all()
            )

    items = data["order_items"]
    checks["order_items.quantity is positive"] = (items["quantity"] > 0).all()

    for column in MONEY_COLUMNS:
        checks[f"order_items.{column} is non-negative"] = (items[column] >= 0).all()

    orders = data["orders"]
    statuses = orders["order_status"]
    checks["orders.order_status has no missing values"] = statuses.notna().all()
    checks["orders.order_status is supported"] = set(
        statuses.dropna().unique()
    ).issubset(ALLOWED_ORDER_STATUSES)
    checks["orders.order_datetime has no missing values"] = (
        orders["order_datetime"].notna().all()
    )
    checks[f"orders cover at least {MIN_MONTHS_OF_DATA} months"] = (
        _month_span(orders) >= MIN_MONTHS_OF_DATA
    )

    checks["orders.customer_id references customers"] = (
        orders["customer_id"].isin(data["customers"]["customer_id"]).all()
    )
    checks["order_items.order_id references orders"] = (
        items["order_id"].isin(orders["order_id"]).all()
    )
    checks["order_items.product_id references products"] = (
        items["product_id"].isin(data["products"]["product_id"]).all()
    )

    checks[f"at least {MIN_ORDER_ITEMS:,} order items"] = len(items) >= MIN_ORDER_ITEMS
    checks[f"at least {MIN_PRODUCTS} products"] = len(data["products"]) >= MIN_PRODUCTS
    checks[f"at least {MIN_CUSTOMERS} customers"] = (
        len(data["customers"]) >= MIN_CUSTOMERS
    )
    checks[f"at least {MIN_BRANDS} brands"] = (
        data["products"]["brand"].nunique() >= MIN_BRANDS
    )
    checks[f"at least {MIN_CATEGORIES} categories"] = (
        data["products"]["product_type"].nunique() >= MIN_CATEGORIES
    )

    failures = [name for name, passed in checks.items() if not passed]

    if failures:
        details = "\n".join(f"- {failure}" for failure in failures)
        raise ValueError(f"Dataset validation failed:\n{details}")

    LOGGER.info("Validation passed (%s checks)", len(checks))


def main() -> None:
    """Validate the raw CSV files without loading them into PostgreSQL."""
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")

    # Imported lazily so `python -m src.validate` does not create a circular
    # import at module load time (pipeline imports this module).
    from src.pipeline import extract_data, transform_data

    validate_data(transform_data(extract_data()))


if __name__ == "__main__":
    main()
