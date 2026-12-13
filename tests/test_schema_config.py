"""Tests for the shared column contract and loader SQL."""

from __future__ import annotations

from src.config import (
    INSERT_QUERIES,
    NUMERIC_COLUMNS,
    TABLE_COLUMNS,
    TABLE_ORDER,
)


def test_table_order_respects_foreign_keys() -> None:
    assert TABLE_ORDER == ("customers", "products", "orders", "order_items")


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
