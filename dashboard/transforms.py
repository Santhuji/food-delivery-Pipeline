"""Pure dataframe and calendar helpers shared by dashboard tabs."""

from __future__ import annotations

from calendar import monthrange
from datetime import date, timedelta

import pandas as pd

PERIOD_HEADINGS = {
    "Day": "Daily",
    "Week": "Weekly",
    "Month": "Monthly",
    "Year": "Yearly",
}


def period_bounds(anchor: date, grain: str) -> tuple[date, date]:
    """Return the inclusive start/end dates for the period containing anchor."""
    if grain == "Week":
        start = anchor - timedelta(days=anchor.weekday())
        return start, start + timedelta(days=6)

    if grain == "Month":
        start = anchor.replace(day=1)
        return start, start.replace(day=monthrange(start.year, start.month)[1])

    if grain == "Year":
        return date(anchor.year, 1, 1), date(anchor.year, 12, 31)

    if grain == "Day":
        return anchor, anchor

    raise ValueError(f"Unsupported grain: {grain}")


def period_labels(keys: pd.Series, grain: str) -> pd.Series:
    """Turn internal period keys into the display labels used on every tab."""
    if grain == "Day":
        return keys.map(lambda hour: f"{int(hour):02d}:00")

    if grain in ("Week", "Month"):
        return pd.to_datetime(keys).dt.strftime("%d %b %Y")

    if grain == "Year":
        return pd.to_datetime(keys).dt.strftime("%b %Y")

    raise ValueError(f"Unsupported grain: {grain}")


def add_period_columns(data: pd.DataFrame, grain: str) -> pd.DataFrame:
    """Add a stable ``_period_sort`` key and a display ``Period`` column.

    Keeping the sort key separate means month names never sort alphabetically
    and every tab labels the same period identically.
    """
    frame = data.copy()

    if grain == "Day":
        frame["_period_sort"] = frame["order_datetime"].dt.hour
    elif grain in ("Week", "Month"):
        frame["_period_sort"] = frame["order_datetime"].dt.normalize()
    elif grain == "Year":
        frame["_period_sort"] = (
            frame["order_datetime"].dt.to_period("M").dt.start_time
        )
    else:
        raise ValueError(f"Unsupported grain: {grain}")

    frame["Period"] = period_labels(frame["_period_sort"], grain)
    return frame


def make_trend(
    data: pd.DataFrame,
    value_column: str,
    grain: str,
) -> pd.DataFrame:
    """Aggregate one metric by period, filling all 24 hours for day views."""
    frame = add_period_columns(data, grain)
    grouped = frame.groupby("_period_sort", as_index=False)[value_column].sum()

    if grain == "Day":
        grouped = (
            grouped.set_index("_period_sort")
            .reindex(range(24), fill_value=0)
            .reset_index()
        )

    grouped["Period"] = period_labels(grouped["_period_sort"], grain)
    return grouped[["Period", value_column]]


def make_category_trend(
    data: pd.DataFrame,
    value_column: str,
    grain: str,
) -> pd.DataFrame:
    """Aggregate a metric by period and category for the stacked bar chart."""
    frame = add_period_columns(data, grain)
    grouped = frame.groupby(
        ["_period_sort", "product_type"],
        as_index=False,
    )[value_column].sum()
    grouped = grouped.sort_values("_period_sort")
    grouped["Period"] = period_labels(grouped["_period_sort"], grain)
    return grouped[["Period", "product_type", value_column]]


def period_name(start: date, end: date, grain: str) -> str:
    """Human-readable label for a period range."""
    if grain == "Week":
        return f"{start:%d %b} – {end:%d %b %Y}"
    if grain == "Month":
        return f"{start:%B %Y}"
    if grain == "Year":
        return str(start.year)
    return f"{start:%d %b %Y}"
