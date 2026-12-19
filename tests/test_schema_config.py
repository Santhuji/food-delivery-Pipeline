"""Tests for the shared column contract and loader SQL."""

from __future__ import annotations

from src.config import (
    API_BASE_URL,
    CATEGORIES,
    CATEGORY_META,
    DASHBOARD_URL,
    INSERT_QUERIES,
    NUMERIC_COLUMNS,
    TABLE_COLUMNS,
    TABLE_ORDER,
    category_slug,
)

EXPECTED_ORDER = (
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


def test_table_order_respects_foreign_keys() -> None:
    assert TABLE_ORDER == EXPECTED_ORDER


def test_insert_sql_is_generated_from_the_column_contract() -> None:
    for table in TABLE_ORDER:
        columns = ", ".join(TABLE_COLUMNS[table])
        placeholders = ", ".join(["%s"] * len(TABLE_COLUMNS[table]))
        assert INSERT_QUERIES[table] == (
            f"INSERT INTO {table} ({columns}) VALUES ({placeholders})"
        )


def test_numeric_columns_are_all_declared_columns_or_foreign_keys() -> None:
    for table, columns in NUMERIC_COLUMNS.items():
        assert set(columns).issubset(TABLE_COLUMNS[table])


def test_every_category_has_tile_metadata() -> None:
    assert set(CATEGORY_META) == set(CATEGORIES)
    slugs = [meta["slug"] for meta in CATEGORY_META.values()]
    assert len(set(slugs)) == len(slugs)
    for meta in CATEGORY_META.values():
        assert meta["icon"]
        assert meta["image"].startswith("/media/categories/")
        assert meta["tint"].startswith("#")


def test_category_slug_is_url_safe() -> None:
    assert category_slug("Personal Care") == "personal-care"
    assert category_slug("  Snacks & More! ") == "snacks-more"


def test_service_urls_have_no_trailing_slash() -> None:
    assert API_BASE_URL.startswith("http")
    assert DASHBOARD_URL.startswith("http")
    assert not API_BASE_URL.endswith("/")
    assert not DASHBOARD_URL.endswith("/")
