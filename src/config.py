"""Project-wide configuration and the table schema contract.

Column names live in one place. The INSERT statements, validation and loader
are all derived from :data:`TABLE_COLUMNS`, so a schema change does not have
to be repeated in several modules.
"""

from __future__ import annotations

from pathlib import Path
from typing import Final

BASE_DIR: Final = Path(__file__).resolve().parent.parent
RAW_DIR: Final = BASE_DIR / "data" / "raw"
PROCESSED_DIR: Final = BASE_DIR / "data" / "processed"

# Parent tables must be loaded before their children because of foreign keys.
TABLE_ORDER: Final = ("customers", "products", "orders", "order_items")

# The single source of truth for every table's columns.
TABLE_COLUMNS: Final = {
    "customers": ("customer_id", "customer_name"),
    "products": ("product_id", "product_name", "brand", "product_type"),
    "orders": (
        "order_id",
        "order_datetime",
        "customer_id",
        "delivery_area",
        "order_status",
    ),
    "order_items": (
        "order_item_id",
        "order_id",
        "product_id",
        "quantity",
        "unit_selling_price",
        "discount_amount",
        "refund_amount",
        "unit_product_cost",
    ),
}

PRIMARY_KEYS: Final = {
    "customers": "customer_id",
    "products": "product_id",
    "orders": "order_id",
    "order_items": "order_item_id",
}

NUMERIC_COLUMNS: Final = {
    "customers": ("customer_id",),
    "products": ("product_id",),
    "orders": ("order_id", "customer_id"),
    "order_items": (
        "order_item_id",
        "order_id",
        "product_id",
        "quantity",
        "unit_selling_price",
        "discount_amount",
        "refund_amount",
        "unit_product_cost",
    ),
}

INTEGER_COLUMNS: Final = {
    "customers": ("customer_id",),
    "products": ("product_id",),
    "orders": ("order_id", "customer_id"),
    "order_items": (
        "order_item_id",
        "order_id",
        "product_id",
        "quantity",
    ),
}

DATETIME_COLUMNS: Final = {"orders": ("order_datetime",)}

MONEY_COLUMNS: Final = (
    "unit_selling_price",
    "unit_product_cost",
    "discount_amount",
    "refund_amount",
)

ALLOWED_ORDER_STATUSES: Final = frozenset({"delivered", "cancelled", "returned"})

EXPECTED_DATABASE: Final = "food_delivery_analytics"

FILES: Final = {name: f"{name}.csv" for name in TABLE_ORDER}


def _insert_sql(table: str) -> str:
    """Build a parameterised INSERT statement for one table."""
    columns = TABLE_COLUMNS[table]
    placeholders = ", ".join(["%s"] * len(columns))
    return f"INSERT INTO {table} ({', '.join(columns)}) VALUES ({placeholders})"


INSERT_QUERIES: Final = {name: _insert_sql(name) for name in TABLE_ORDER}
