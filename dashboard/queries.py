"""Read-only SQL used by the Streamlit dashboard.

All filtering happens in PostgreSQL. The dashboard does not download the whole
analytics view and then filter it in pandas.
"""

from __future__ import annotations

from collections.abc import Sequence
from datetime import date, timedelta

import pandas as pd
from sqlalchemy import TextClause, bindparam, text
from sqlalchemy.engine import Engine

# Explicit projection keeps the payload predictable and documents which
# columns the dashboard relies on.
ORDER_ITEM_COLUMNS = (
    "order_id",
    "order_item_id",
    "order_datetime",
    "customer_id",
    "delivery_area",
    "order_status",
    "product_id",
    "product_name",
    "brand",
    "product_type",
    "quantity",
    "unit_selling_price",
    "unit_product_cost",
    "gross_sales",
    "discount_amount",
    "refund_amount",
    "net_sales",
    "product_cost",
    "product_profit",
    "units_sold",
)

_SELECT_ORDER_ITEMS = ",\n    ".join(ORDER_ITEM_COLUMNS)


def _where(
    start_date: date | None = None,
    end_date: date | None = None,
    categories: Sequence[str] | None = None,
    brands: Sequence[str] | None = None,
) -> tuple[str, dict[str, object]]:
    """Build a parameterised WHERE clause for ``order_item_metrics``.

    ``end_date`` is inclusive. The SQL uses a half-open timestamp range so the
    index on ``order_datetime`` can be used. An empty category/brand sequence
    deliberately returns no rows.
    """
    clauses: list[str] = []
    params: dict[str, object] = {}

    if start_date is not None:
        clauses.append("order_datetime >= :start_date")
        params["start_date"] = start_date

    if end_date is not None:
        clauses.append("order_datetime < :end_date")
        params["end_date"] = end_date + timedelta(days=1)

    if categories is not None:
        if categories:
            clauses.append("product_type IN :categories")
            params["categories"] = list(categories)
        else:
            clauses.append("FALSE")

    if brands is not None:
        if brands:
            clauses.append("brand IN :brands")
            params["brands"] = list(brands)
        else:
            clauses.append("FALSE")

    if not clauses:
        return "", params

    return " WHERE " + " AND ".join(clauses), params


def _with_expanding_params(
    query: TextClause,
    params: dict[str, object],
) -> TextClause:
    """Tell SQLAlchemy which list parameters should expand into IN clauses."""
    for name in ("categories", "brands", "product_ids"):
        if name in params:
            query = query.bindparams(bindparam(name, expanding=True))
    return query


def fetch_filter_options(
    engine: Engine,
) -> tuple[date, date, list[str], list[str]]:
    """Return the date bounds and filter values for the sidebar."""
    with engine.connect() as connection:
        bounds = (
            connection.execute(
                text(
                    """
                SELECT
                    MIN(order_datetime)::date AS min_date,
                    MAX(order_datetime)::date AS max_date
                FROM order_item_metrics
                """
                )
            )
            .mappings()
            .one()
        )

        categories = [
            row[0]
            for row in connection.execute(
                text(
                    """
                    SELECT DISTINCT product_type
                    FROM order_item_metrics
                    WHERE product_type IS NOT NULL
                    ORDER BY product_type
                    """
                )
            )
        ]

        brands = [
            row[0]
            for row in connection.execute(
                text(
                    """
                    SELECT DISTINCT brand
                    FROM order_item_metrics
                    WHERE brand IS NOT NULL
                    ORDER BY brand
                    """
                )
            )
        ]

    if bounds["min_date"] is None or bounds["max_date"] is None:
        raise RuntimeError("The analytics view is empty.")

    return bounds["min_date"], bounds["max_date"], categories, brands


def fetch_order_items(
    engine: Engine,
    start_date: date,
    end_date: date,
    categories: Sequence[str],
    brands: Sequence[str],
) -> pd.DataFrame:
    """Fetch order-item rows for one period and the sidebar filters."""
    where, params = _where(start_date, end_date, categories, brands)
    query = _with_expanding_params(
        text(
            f"""
            SELECT
                {_SELECT_ORDER_ITEMS}
            FROM order_item_metrics
            {where}
            """
        ),
        params,
    )

    with engine.connect() as connection:
        return pd.read_sql_query(query, connection, params=params)


def fetch_top_brands(
    engine: Engine,
    start_date: date,
    end_date: date,
    categories: Sequence[str],
    brands: Sequence[str],
    limit: int = 5,
) -> pd.DataFrame:
    """Return brands ranked by net sales, then units."""
    where, params = _where(start_date, end_date, categories, brands)
    params["limit"] = limit
    query = _with_expanding_params(
        text(
            f"""
            SELECT
                brand,
                SUM(net_sales) AS net_sales,
                SUM(units_sold) AS units_sold
            FROM order_item_metrics
            {where}
            GROUP BY brand
            ORDER BY net_sales DESC, units_sold DESC, brand ASC
            LIMIT :limit
            """
        ),
        params,
    )

    with engine.connect() as connection:
        return pd.read_sql_query(query, connection, params=params)


def fetch_best_seller(
    engine: Engine,
    start_date: date,
    end_date: date,
    categories: Sequence[str],
    brands: Sequence[str],
) -> pd.DataFrame:
    """Return the product with the most units in a period.

    Ties are broken by net sales and then product name so the result is
    deterministic.
    """
    where, params = _where(start_date, end_date, categories, brands)
    query = _with_expanding_params(
        text(
            f"""
            SELECT
                product_id,
                product_name,
                brand,
                product_type,
                SUM(units_sold) AS units_sold,
                SUM(net_sales) AS net_sales
            FROM order_item_metrics
            {where}
            GROUP BY product_id, product_name, brand, product_type
            ORDER BY units_sold DESC, net_sales DESC, product_name ASC
            LIMIT 1
            """
        ),
        params,
    )

    with engine.connect() as connection:
        return pd.read_sql_query(query, connection, params=params)


def fetch_top_products_for_year(
    engine: Engine,
    year: int,
    categories: Sequence[str],
    brands: Sequence[str],
    limit: int = 5,
) -> pd.DataFrame:
    """Return the top products by net sales for a calendar year."""
    where, params = _where(
        date(year, 1, 1),
        date(year, 12, 31),
        categories,
        brands,
    )
    params["limit"] = limit
    query = _with_expanding_params(
        text(
            f"""
            SELECT
                product_id,
                product_name,
                brand,
                product_type,
                SUM(units_sold) AS units_sold,
                SUM(net_sales) AS net_sales
            FROM order_item_metrics
            {where}
            GROUP BY product_id, product_name, brand, product_type
            ORDER BY net_sales DESC, units_sold DESC, product_name ASC
            LIMIT :limit
            """
        ),
        params,
    )

    with engine.connect() as connection:
        return pd.read_sql_query(query, connection, params=params)


def fetch_monthly_product_trend(
    engine: Engine,
    product_ids: Sequence[int],
    year: int,
    categories: Sequence[str],
    brands: Sequence[str],
) -> pd.DataFrame:
    """Return monthly net sales for the selected products in one year."""
    if not product_ids:
        return pd.DataFrame(
            columns=["product_id", "product_name", "month_number", "net_sales"]
        )

    where, params = _where(
        date(year, 1, 1),
        date(year, 12, 31),
        categories,
        brands,
    )
    params["product_ids"] = list(product_ids)
    where = (
        f"{where} AND product_id IN :product_ids"
        if where
        else " WHERE product_id IN :product_ids"
    )
    query = _with_expanding_params(
        text(
            f"""
            SELECT
                product_id,
                product_name,
                EXTRACT(MONTH FROM order_datetime)::int AS month_number,
                SUM(net_sales) AS net_sales
            FROM order_item_metrics
            {where}
            GROUP BY product_id, product_name, month_number
            ORDER BY product_id, month_number
            """
        ),
        params,
    )

    with engine.connect() as connection:
        return pd.read_sql_query(query, connection, params=params)
