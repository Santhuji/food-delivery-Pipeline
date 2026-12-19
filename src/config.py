"""Project-wide configuration and the table schema contract.

Column names live in one place. The INSERT statements, validation and loader
are all derived from :data:`TABLE_COLUMNS`, so a schema change does not have
to be repeated in several modules.
"""

from __future__ import annotations

import os
import re
from pathlib import Path
from typing import Final

from dotenv import load_dotenv

BASE_DIR: Final = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")

RAW_DIR: Final = BASE_DIR / "data" / "raw"
PROCESSED_DIR: Final = BASE_DIR / "data" / "processed"

APP_ENV: Final = os.getenv("APP_ENV", "development").lower()
DEFAULT_APP_SECRET_KEY: Final = "local-dev-secret-change-me"
PLACEHOLDER_APP_SECRET_KEY: Final = "replace-with-a-long-random-secret"
APP_SECRET_KEY: Final = os.getenv("APP_SECRET_KEY", DEFAULT_APP_SECRET_KEY)
AUTH_RATE_LIMIT: Final = 12
AUTH_RATE_WINDOW_SECONDS: Final = 60
WEB_WRITE_LOCK_NAME: Final = "food-delivery-web-writes"

API_BASE_URL: Final = os.getenv("API_BASE_URL", "http://127.0.0.1:8000").rstrip(
    "/"
)
DASHBOARD_URL: Final = os.getenv(
    "DASHBOARD_URL", "http://127.0.0.1:8501"
).rstrip("/")

STORE_NAME: Final = os.getenv("STORE_NAME", "Fresh Basket")
STORE_TAGLINE: Final = os.getenv(
    "STORE_TAGLINE", "Fresh food, delivered to your door."
)
STORE_CURRENCY: Final = os.getenv("STORE_CURRENCY", "INR")
STORE_LOCALE: Final = os.getenv("STORE_LOCALE", "en-IN")

CATEGORIES: Final = (
    "Fruits",
    "Vegetables",
    "Pulses",
    "Beverages",
    "Snacks",
    "Dairy",
    "Bakery",
    "Staples",
    "Personal Care",
)
CATEGORY_META: Final[dict[str, dict[str, str]]] = {
    "Fruits": {
        "slug": "fruits",
        "icon": "🍎",
        "image": "/media/categories/fruits.svg",
        "tint": "#e8f6e9",
    },
    "Vegetables": {
        "slug": "vegetables",
        "icon": "🥬",
        "image": "/media/categories/vegetables.svg",
        "tint": "#e6f5ec",
    },
    "Pulses": {
        "slug": "pulses",
        "icon": "🫘",
        "image": "/media/categories/pulses.svg",
        "tint": "#f7f0df",
    },
    "Beverages": {
        "slug": "beverages",
        "icon": "🧃",
        "image": "/media/categories/beverages.svg",
        "tint": "#e8f4fa",
    },
    "Snacks": {
        "slug": "snacks",
        "icon": "🍿",
        "image": "/media/categories/snacks.svg",
        "tint": "#fff3dd",
    },
    "Dairy": {
        "slug": "dairy",
        "icon": "🥛",
        "image": "/media/categories/dairy.svg",
        "tint": "#eaf2fb",
    },
    "Bakery": {
        "slug": "bakery",
        "icon": "🍞",
        "image": "/media/categories/bakery.svg",
        "tint": "#fbf0df",
    },
    "Staples": {
        "slug": "staples",
        "icon": "🌾",
        "image": "/media/categories/staples.svg",
        "tint": "#f8f1dc",
    },
    "Personal Care": {
        "slug": "personal-care",
        "icon": "🧴",
        "image": "/media/categories/personal-care.svg",
        "tint": "#f2ecfa",
    },
}


def category_slug(name: str) -> str:
    """Return a URL-safe slug for a product category name."""
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-") or "category"


ADMIN_USERNAME: Final = os.getenv("ADMIN_USERNAME", "system")
ADMIN_PASSWORD: Final = os.getenv("ADMIN_PASSWORD", "123456")
if APP_ENV == "production" and ADMIN_PASSWORD == "123456":
    raise RuntimeError(
        "ADMIN_PASSWORD must be set explicitly when APP_ENV=production."
    )
SEED_DEMO_USERS: Final = os.getenv(
    "SEED_DEMO_USERS", str(APP_ENV != "production")
).lower() in {"1", "true", "yes"}

# Parent tables must be loaded before their children because of foreign keys.
TABLE_ORDER: Final = (
    "customers",
    "products",
    "product_variants",
    "delivery_agents",
    "price_history",
    "orders",
    "order_items",
    "order_status_history",
    "refund_history",
)

# Trigger-populated archive tables are intentionally excluded from the loader.
ARCHIVE_TABLES: Final = ("deleted_orders", "deleted_order_items")

# Web application tables are seeded separately from the CSV dataset.
APP_USER_COLUMNS: Final = (
    "user_id",
    "username",
    "full_name",
    "password_hash",
    "customer_id",
    "role",
    "is_active",
    "created_at",
)
APP_USER_ROLE_CUSTOMER: Final = "customer"
APP_USER_ROLE_ADMIN: Final = "admin"
APP_USER_COLUMNS_SQL: Final = (
    "username, full_name, password_hash, customer_id, role, is_active, "
    "created_at"
)
APP_USER_INSERT: Final = (
    f"INSERT INTO app_users ({APP_USER_COLUMNS_SQL}) "
    "VALUES (%s, %s, %s, %s, %s, %s, %s) "
    "RETURNING user_id, username, full_name, customer_id"
)
APP_USER_UPSERT: Final = (
    f"INSERT INTO app_users ({APP_USER_COLUMNS_SQL}) "
    "VALUES (%s, %s, %s, %s, %s, %s, %s) "
    "ON CONFLICT (username) DO UPDATE SET "
    "full_name = EXCLUDED.full_name, "
    "password_hash = EXCLUDED.password_hash, "
    "customer_id = EXCLUDED.customer_id, "
    "role = EXCLUDED.role, "
    "is_active = EXCLUDED.is_active"
)

TABLE_COLUMNS: Final = {
    "customers": ("customer_id", "customer_name", "customer_address"),
    "products": ("product_id", "product_name", "brand", "product_type"),
    "product_variants": (
        "variant_id",
        "product_id",
        "variant_name",
        "quantity_grams",
        "unit_selling_price",
        "unit_product_cost",
    ),
    "delivery_agents": ("delivery_id", "delivery_name"),
    "price_history": (
        "price_id",
        "customer_id",
        "variant_id",
        "unit_selling_price",
        "effective_from",
        "effective_to",
    ),
    "orders": (
        "order_id",
        "order_datetime",
        "customer_id",
        "delivery_area",
        "delivery_id",
        "order_status",
        "order_source",
    ),
    "order_items": (
        "order_item_id",
        "order_id",
        "product_id",
        "variant_id",
        "quantity",
        "unit_selling_price",
        "discount_amount",
        "refund_amount",
        "unit_product_cost",
    ),
    "order_status_history": (
        "status_id",
        "order_id",
        "order_status",
        "changed_at",
    ),
    "refund_history": (
        "refund_id",
        "order_item_id",
        "refund_amount",
        "refund_date",
        "reason",
    ),
}

PRIMARY_KEYS: Final = {
    "customers": "customer_id",
    "products": "product_id",
    "product_variants": "variant_id",
    "delivery_agents": "delivery_id",
    "price_history": "price_id",
    "orders": "order_id",
    "order_items": "order_item_id",
    "order_status_history": "status_id",
    "refund_history": "refund_id",
}

NUMERIC_COLUMNS: Final = {
    "customers": ("customer_id",),
    "products": ("product_id",),
    "product_variants": (
        "variant_id",
        "product_id",
        "quantity_grams",
        "unit_selling_price",
        "unit_product_cost",
    ),
    "delivery_agents": ("delivery_id",),
    "price_history": (
        "price_id",
        "customer_id",
        "variant_id",
        "unit_selling_price",
    ),
    "orders": ("order_id", "customer_id", "delivery_id"),
    "order_items": (
        "order_item_id",
        "order_id",
        "product_id",
        "variant_id",
        "quantity",
        "unit_selling_price",
        "discount_amount",
        "refund_amount",
        "unit_product_cost",
    ),
    "order_status_history": ("status_id", "order_id"),
    "refund_history": ("refund_id", "order_item_id", "refund_amount"),
}

INTEGER_COLUMNS: Final = {
    "customers": ("customer_id",),
    "products": ("product_id",),
    "product_variants": ("variant_id", "product_id", "quantity_grams"),
    "delivery_agents": ("delivery_id",),
    "price_history": ("price_id", "customer_id", "variant_id"),
    "orders": ("order_id", "customer_id", "delivery_id"),
    "order_items": (
        "order_item_id",
        "order_id",
        "product_id",
        "variant_id",
        "quantity",
    ),
    "order_status_history": ("status_id", "order_id"),
    "refund_history": ("refund_id", "order_item_id"),
}

DATETIME_COLUMNS: Final = {
    "price_history": ("effective_from", "effective_to"),
    "orders": ("order_datetime",),
    "order_status_history": ("changed_at",),
    "refund_history": ("refund_date",),
}

MONEY_COLUMNS: Final = (
    "unit_selling_price",
    "unit_product_cost",
    "discount_amount",
    "refund_amount",
)

ALLOWED_ORDER_STATUSES: Final = frozenset(
    {"delivered", "cancelled", "returned"}
)
ALLOWED_HISTORY_STATUSES: Final = ALLOWED_ORDER_STATUSES | {"placed"}

ALLOWED_ORDER_SOURCES: Final = frozenset({"etl", "web"})
DEFAULT_ORDER_SOURCE: Final = "etl"
WEB_ORDER_SOURCE: Final = "web"

EXPECTED_DATABASE: Final = "food_delivery_analytics"

FILES: Final = {name: f"{name}.csv" for name in TABLE_ORDER}


def _insert_sql(table: str) -> str:
    """Build a parameterised INSERT statement for one table."""
    columns = TABLE_COLUMNS[table]
    placeholders = ", ".join(["%s"] * len(columns))
    return f"INSERT INTO {table} ({', '.join(columns)}) VALUES ({placeholders})"


def _upsert_sql(table: str) -> str:
    """Build an INSERT whose primary-key conflicts update existing rows."""
    columns = TABLE_COLUMNS[table]
    placeholders = ", ".join(["%s"] * len(columns))
    updates = ", ".join(
        f"{column} = EXCLUDED.{column}"
        for column in columns
        if column != PRIMARY_KEYS[table]
    )
    return (
        f"INSERT INTO {table} ({', '.join(columns)}) "
        f"VALUES ({placeholders}) "
        f"ON CONFLICT ({PRIMARY_KEYS[table]}) DO UPDATE SET {updates}"
    )


INSERT_QUERIES: Final = {name: _insert_sql(name) for name in TABLE_ORDER}
UPSERT_QUERIES: Final = {name: _upsert_sql(name) for name in TABLE_ORDER}
