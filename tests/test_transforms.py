"""Tests for the reusable dashboard period/trend helpers."""

from __future__ import annotations

from datetime import date

import pandas as pd

from dashboard.transforms import (
    make_category_trend,
    make_trend,
    period_bounds,
    period_name,
)


def _frame() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "order_datetime": pd.to_datetime(
                [
                    "2026-01-01 10:15:00",
                    "2026-01-01 10:45:00",
                    "2026-01-02 11:00:00",
                    "2026-03-01 09:00:00",
                ]
            ),
            "product_type": ["Dairy", "Dairy", "Snacks", "Dairy"],
            "net_sales": [5.0, 7.0, 3.0, 11.0],
            "units_sold": [1, 2, 3, 4],
        }
    )


def test_period_bounds_week_month_year() -> None:
    assert period_bounds(date(2026, 1, 1), "Week") == (
        date(2025, 12, 29),
        date(2026, 1, 4),
    )
    assert period_bounds(date(2026, 2, 10), "Month") == (
        date(2026, 2, 1),
        date(2026, 2, 28),
    )
    assert period_bounds(date(2026, 7, 4), "Year") == (
        date(2026, 1, 1),
        date(2026, 12, 31),
    )
    assert period_bounds(date(2026, 7, 4), "Day") == (
        date(2026, 7, 4),
        date(2026, 7, 4),
    )


def test_period_name_matches_grain() -> None:
    assert period_name(date(2026, 1, 5), date(2026, 1, 11), "Week") == (
        "05 Jan – 11 Jan 2026"
    )
    assert period_name(date(2026, 1, 1), date(2026, 1, 31), "Month") == (
        "January 2026"
    )
    assert period_name(date(2026, 1, 1), date(2026, 12, 31), "Year") == "2026"


def test_daily_trend_fills_all_hours() -> None:
    trend = make_trend(_frame(), "net_sales", "Day")

    assert len(trend) == 24
    assert trend.loc[trend["Period"] == "10:00", "net_sales"].item() == 12.0
    assert trend.loc[trend["Period"] == "11:00", "net_sales"].item() == 3.0
    assert trend.loc[trend["Period"] == "00:00", "net_sales"].item() == 0.0


def test_month_trend_uses_consistent_date_labels() -> None:
    trend = make_trend(_frame(), "net_sales", "Month")

    assert trend["Period"].tolist() == [
        "01 Jan 2026",
        "02 Jan 2026",
        "01 Mar 2026",
    ]
    assert trend["net_sales"].tolist() == [12.0, 3.0, 11.0]


def test_year_trend_uses_month_labels() -> None:
    trend = make_trend(_frame(), "net_sales", "Year")

    assert trend["Period"].tolist() == ["Jan 2026", "Mar 2026"]
    assert trend["net_sales"].tolist() == [15.0, 11.0]


def test_category_trend_reuses_the_same_period_labels() -> None:
    trend = make_category_trend(_frame(), "net_sales", "Month")

    assert trend["Period"].unique().tolist() == [
        "01 Jan 2026",
        "02 Jan 2026",
        "01 Mar 2026",
    ]
    assert (
        trend.loc[trend["product_type"] == "Dairy", "net_sales"].sum() == 23.0
    )
