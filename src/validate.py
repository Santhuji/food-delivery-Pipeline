"""Dataset validation for the ETL pipeline.

Validation is deliberately separate from transformation: a failure must stop
the pipeline before the load step truncates any database table.
"""

from __future__ import annotations

import logging
from collections.abc import Mapping

import pandas as pd

from src.config import (
    ALLOWED_HISTORY_STATUSES,
    ALLOWED_ORDER_SOURCES,
    ALLOWED_ORDER_STATUSES,
    MONEY_COLUMNS,
    NUMERIC_COLUMNS,
    PRIMARY_KEYS,
    TABLE_COLUMNS,
)

LOGGER = logging.getLogger(__name__)

MIN_ORDER_ITEMS = 5000
MIN_MONTHS_OF_DATA = 12
MIN_PRODUCTS = 30
MIN_CUSTOMERS = 100
MIN_BRANDS = 5
MIN_CATEGORIES = 5
MIN_VARIANTS_PER_PRODUCT = 3
MIN_DELIVERY_AGENTS = 5


def _month_span(orders: pd.DataFrame) -> int:
    """Return the inclusive number of calendar months covered by orders."""
    dates = pd.to_datetime(orders["order_datetime"])
    if dates.empty or dates.isna().all():
        return 0
    span = dates.max().to_period("M") - dates.min().to_period("M")
    return span.n + 1


def validate_data(data: Mapping[str, pd.DataFrame]) -> None:
    """Raise ``ValueError`` if any dataset-level check fails."""
    for table, columns in TABLE_COLUMNS.items():
        missing = set(columns) - set(data[table].columns)
        if missing:
            raise ValueError(f"{table} is missing columns: {sorted(missing)}")

    checks: dict[str, bool] = {}

    for table, key in PRIMARY_KEYS.items():
        frame = data[table]
        checks[f"{table}.{key} has no missing values"] = (
            frame[key].notna().all()
        )
        checks[f"{table}.{key} is unique"] = frame[key].is_unique

    for table, columns in NUMERIC_COLUMNS.items():
        for column in columns:
            name = f"{table}.{column} has no missing values"
            checks[name] = data[table][column].notna().all()

    for column in MONEY_COLUMNS:
        for table in ("order_items", "product_variants", "price_history"):
            if column in data[table]:
                name = f"{table}.{column} is non-negative"
                checks[name] = (data[table][column] >= 0).all()

    items = data["order_items"]
    orders = data["orders"]
    variants = data["product_variants"]
    history = data["order_status_history"]
    refunds = data["refund_history"]
    prices = data["price_history"]

    checks["order_items.quantity is positive"] = (items["quantity"] > 0).all()
    checks["product_variants.quantity_grams is positive"] = (
        variants["quantity_grams"] > 0
    ).all()

    gross = items["quantity"] * items["unit_selling_price"]
    checks["order_items.discount does not exceed gross"] = (
        items["discount_amount"] <= gross
    ).all()
    checks["order_items.refund does not exceed gross"] = (
        items["refund_amount"] <= gross
    ).all()
    checks["order_items.discount plus refund does not exceed gross"] = (
        items["discount_amount"] + items["refund_amount"] <= gross + 0.01
    ).all()

    statuses = orders["order_status"]
    checks["orders.order_status has no missing values"] = statuses.notna().all()
    checks["orders.order_status is supported"] = set(
        statuses.dropna().unique()
    ).issubset(ALLOWED_ORDER_STATUSES)
    checks["orders.order_datetime has no missing values"] = (
        orders["order_datetime"].notna().all()
    )
    checks["orders.order_source has no missing values"] = (
        orders["order_source"].notna().all()
    )
    checks["orders.order_source is supported"] = set(
        orders["order_source"].dropna().unique()
    ).issubset(ALLOWED_ORDER_SOURCES)
    checks[f"orders cover at least {MIN_MONTHS_OF_DATA} months"] = (
        _month_span(orders) >= MIN_MONTHS_OF_DATA
    )

    returned_ids = set(orders.loc[statuses == "returned", "order_id"])
    returned_items = items["order_id"].isin(returned_ids)
    checks["returned items have a refund"] = (
        items.loc[returned_items, "refund_amount"] > 0
    ).all()
    checks["non-returned items have no refund"] = (
        items.loc[~returned_items, "refund_amount"] == 0
    ).all()

    checks["orders.customer_id references customers"] = (
        orders["customer_id"].isin(data["customers"]["customer_id"]).all()
    )
    checks["orders.delivery_id references delivery_agents"] = (
        orders["delivery_id"].isin(data["delivery_agents"]["delivery_id"]).all()
    )
    checks["order_items.order_id references orders"] = (
        items["order_id"].isin(orders["order_id"]).all()
    )
    checks["order_items.product_id references products"] = (
        items["product_id"].isin(data["products"]["product_id"]).all()
    )
    checks["order_items.variant_id references product_variants"] = (
        items["variant_id"].isin(variants["variant_id"]).all()
    )
    variant_product = variants.set_index("variant_id")["product_id"]
    checks["order_items.variant matches product"] = (
        items["product_id"].eq(items["variant_id"].map(variant_product)).all()
    )

    checks["product_variants.product_id references products"] = (
        variants["product_id"].isin(data["products"]["product_id"]).all()
    )
    checks["price_history.customer_id references customers"] = (
        prices["customer_id"].isin(data["customers"]["customer_id"]).all()
    )
    checks["price_history.variant_id references product_variants"] = (
        prices["variant_id"].isin(variants["variant_id"]).all()
    )
    checks["price_history.effective_to is not before effective_from"] = (
        prices["effective_to"].isna()
        | (prices["effective_to"] >= prices["effective_from"])
    ).all()

    checks["order_status_history.order_id references orders"] = (
        history["order_id"].isin(orders["order_id"]).all()
    )
    checks["order_status_history.order_status is supported"] = set(
        history["order_status"].unique()
    ).issubset(ALLOWED_HISTORY_STATUSES)
    checks["refund_history.order_item_id references order_items"] = (
        refunds["order_item_id"].isin(items["order_item_id"]).all()
    )
    checks["refund_history has one row per order item"] = refunds[
        "order_item_id"
    ].is_unique

    checks[f"at least {MIN_ORDER_ITEMS:,} order items"] = (
        len(items) >= MIN_ORDER_ITEMS
    )
    checks[f"at least {MIN_PRODUCTS} products"] = (
        len(data["products"]) >= MIN_PRODUCTS
    )
    checks[f"at least {MIN_CUSTOMERS} customers"] = (
        len(data["customers"]) >= MIN_CUSTOMERS
    )
    checks[f"at least {MIN_BRANDS} brands"] = (
        data["products"]["brand"].nunique() >= MIN_BRANDS
    )
    checks[f"at least {MIN_CATEGORIES} categories"] = (
        data["products"]["product_type"].nunique() >= MIN_CATEGORIES
    )
    checks[f"at least {MIN_VARIANTS_PER_PRODUCT} variants per product"] = (
        variants.groupby("product_id")["variant_id"].count().min()
        >= MIN_VARIANTS_PER_PRODUCT
    )
    checks[f"at least {MIN_DELIVERY_AGENTS} delivery agents"] = (
        len(data["delivery_agents"]) >= MIN_DELIVERY_AGENTS
    )

    failures = [name for name, passed in checks.items() if not passed]
    if failures:
        details = "\n".join(f"- {failure}" for failure in failures)
        raise ValueError(f"Dataset validation failed:\n{details}")

    LOGGER.info("Validation passed (%s checks)", len(checks))


def main() -> None:
    """Validate the raw CSV files without loading them into PostgreSQL."""
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")

    from src.pipeline import extract_data, transform_data

    validate_data(transform_data(extract_data()))


if __name__ == "__main__":
    main()
