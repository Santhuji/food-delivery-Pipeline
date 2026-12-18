"""Dashboard sections and sidebar controls."""

from __future__ import annotations

from datetime import date

import pandas as pd
import plotly.express as px
import streamlit as st

from dashboard import data
from dashboard.queries import fetch_monthly_summary, fetch_period_summary
from dashboard.transforms import (
    PERIOD_HEADINGS,
    make_category_trend,
    make_trend,
    period_bounds,
    period_name,
)
from dashboard.ui import METRIC_LABELS, download_csv, inject_styles, money
from src.database import get_engine

TAB_NAMES = (
    "🎯 Key Insights",
    "🏠 Overview",
    "📊 Sales & Trends",
    "🥗 Categories",
    "🏆 Products",
    "🏷️ Brands",
    "👥 Customers",
    "📍 Delivery Areas",
    "📋 Data Explorer",
)


def render_page_header() -> None:
    st.set_page_config(
        page_icon="🍔",
        page_title="Food Delivery Analytics",
        layout="wide",
    )
    inject_styles()
    st.title("🍔 Food Delivery Analytics")
    st.caption("Sales intelligence | Product performance | Customer insights")


def render_tabs(
    filtered: pd.DataFrame,
    start: date,
    end: date,
    grain: str,
    min_date: date,
    max_date: date,
    categories: tuple[str, ...],
    brands: tuple[str, ...],
) -> None:
    renderers = (
        lambda: render_insights(
            filtered, min_date, max_date, categories, brands
        ),
        lambda: render_overview(filtered, grain),
        lambda: render_sales(filtered, grain),
        lambda: render_categories(filtered, grain),
        lambda: render_products(filtered),
        lambda: render_brands(filtered),
        lambda: render_customers(filtered, grain),
        lambda: render_areas(filtered),
        lambda: render_explorer(filtered),
    )
    for tab, renderer in zip(st.tabs(TAB_NAMES), renderers, strict=True):
        with tab:
            renderer()
    render_daily_summary(start, end)
    st.caption(
        "Cancelled orders are excluded. Refunds and discounts reduce "
        "net sales. Only delivered orders contribute units and cost."
    )


def setup_sidebar(
    min_date: date, max_date: date, categories: list[str], brands: list[str]
) -> tuple[date, date, str, tuple[str, ...], tuple[str, ...]]:
    grain = st.sidebar.radio(
        "Reporting period",
        ["Day", "Week", "Month", "Year"],
        horizontal=True,
        key="reporting_grain",
    )
    if grain == "Day":
        start = end = st.sidebar.date_input(
            "Select day", value=max_date, min_value=min_date, max_value=max_date
        )
    elif grain == "Week":
        chosen = st.sidebar.date_input(
            "Choose a date in the week",
            value=max_date,
            min_value=min_date,
            max_value=max_date,
        )
        start, end = period_bounds(chosen, "Week")
        st.sidebar.caption(f"Week: {period_name(start, end, 'Week')}")
    elif grain == "Month":
        months = pd.period_range(
            pd.Timestamp(min_date).to_period("M"),
            pd.Timestamp(max_date).to_period("M"),
            freq="M",
        )
        selected = st.sidebar.selectbox(
            "Select month",
            list(reversed(months)),
            format_func=lambda value: value.strftime("%B %Y"),
        )
        start = selected.start_time.date()
        end = selected.end_time.date()
    else:
        year = st.sidebar.selectbox(
            "Select year", list(range(max_date.year, min_date.year - 1, -1))
        )
        start, end = date(year, 1, 1), date(year, 12, 31)

    st.sidebar.divider()
    st.sidebar.caption(
        f"Data available: {min_date:%d %b %Y} to {max_date:%d %b %Y}"
    )
    selected_categories = st.sidebar.multiselect(
        "Product categories", options=categories, default=categories
    )
    selected_brands = st.sidebar.multiselect(
        "Brands", options=brands, default=brands
    )
    return (
        max(start, min_date),
        min(end, max_date),
        grain,
        tuple(selected_categories),
        tuple(selected_brands),
    )


def render_header(
    filtered: pd.DataFrame, start: date, end: date, grain: str
) -> None:
    net = filtered["net_sales"].sum()
    profit = filtered["product_profit"].sum()
    margin = profit / net * 100 if net else 0
    st.subheader(f"{PERIOD_HEADINGS[grain]} Report")
    st.caption(f"Showing {start:%d %b %Y} – {end:%d %b %Y}")
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("💰 Net Sales", money(net))
    c2.metric("🧾 Orders", f"{filtered['order_id'].nunique():,}")
    c3.metric("📦 Units Sold", f"{filtered['units_sold'].sum():,.0f}")
    c4.metric("📈 Product Profit", money(profit))
    c5, c6, c7 = st.columns(3)
    c5.metric("Profit Margin", f"{margin:.2f}%")
    c6.metric("Customers", f"{filtered['customer_id'].nunique():,}")
    c7.metric(
        "Products Sold",
        f"{filtered.loc[filtered['units_sold'] > 0, 'product_id'].nunique():,}",
    )
    st.divider()


def render_insights(
    filtered: pd.DataFrame,
    min_date: date,
    max_date: date,
    categories: tuple[str, ...],
    brands: tuple[str, ...],
) -> None:
    st.subheader("Key Insights")
    today = date.today()
    ref = min(max(today, min_date), max_date)
    month_start, month_end = period_bounds(ref, "Month")
    is_current = period_bounds(today, "Month") == (month_start, month_end)
    st.markdown("### FR-01 — Top brand for the month")
    st.caption(
        f"{period_name(month_start, month_end, 'Month')} "
        f"({'current month' if is_current else 'latest available month'})"
    )
    month_brands = data.get_top_brands(
        month_start, month_end, categories, brands
    )
    if month_brands.empty:
        st.info("No brand sales are available for this month.")
    else:
        leader = month_brands.iloc[0]
        a, b, c = st.columns(3)
        a.metric("Top brand", str(leader["brand"]))
        b.metric("Net sales", money(leader["net_sales"]))
        c.metric("Units sold", f"{leader['units_sold']:,.0f}")
        st.dataframe(month_brands, width="stretch", hide_index=True)
        download_csv(month_brands, "top_brands_current_month.csv")

    st.markdown("### FR-02 — Best-selling product by units")
    rows: list[dict[str, object]] = []
    cols = st.columns(3)
    for col, grain in zip(cols, ("Week", "Month", "Year"), strict=True):
        start, end = period_bounds(ref, grain)
        best = data.get_best_seller(start, end, categories, brands)
        label = {
            "Week": "This week",
            "Month": "This month",
            "Year": "This year",
        }[grain]
        with col:
            st.markdown(f"**{label}**")
            st.caption(period_name(start, end, grain))
            if best.empty:
                st.info("No sales in this period.")
                continue
            row = best.iloc[0]
            st.metric(
                str(row["product_name"]), f"{row['units_sold']:,.0f} units"
            )
            st.caption(f"{money(row['net_sales'])} net sales")
            rows.append(
                {
                    "Period": label,
                    "Product": row["product_name"],
                    "Units": row["units_sold"],
                    "Net Sales": row["net_sales"],
                }
            )
    if rows:
        table = pd.DataFrame(rows)
        st.dataframe(table, width="stretch", hide_index=True)
        download_csv(table, "best_sellers_week_month_year.csv")
    st.caption("Ties are broken by net sales, then product name.")

    st.markdown("### FR-03 — Top five products for a year")
    years = list(range(max_date.year, min_date.year - 1, -1))
    default_year = ref.year if ref.year in years else years[0]
    year = st.selectbox(
        "Choose a year for the product trend",
        years,
        index=years.index(default_year),
        key="fr03_year",
    )
    top_products = data.get_top_products(year, categories, brands)
    if top_products.empty:
        st.info("No product sales are available for this year.")
        return
    ranked = top_products.copy()
    ranked.insert(0, "Rank", range(1, len(ranked) + 1))
    st.dataframe(ranked, width="stretch", hide_index=True)
    fig = px.bar(
        top_products.sort_values("net_sales"),
        x="net_sales",
        y="product_name",
        orientation="h",
        title=f"Top Five Products by Net Sales — {year}",
        labels={"net_sales": "Net Sales (₹)", "product_name": "Product"},
    )
    st.plotly_chart(fig, width="stretch", key="fr03_top_products_bar")
    trend = data.get_monthly_trend(
        tuple(top_products["product_id"]), year, categories, brands
    )
    _render_monthly_trend(trend, year, top_products["product_name"].tolist())
    download_csv(top_products, f"top_products_{year}.csv")

    st.markdown("### Top Five Customers for a year")
    top_customers = data.get_top_customers(year, categories, brands)
    if top_customers.empty:
        st.info("No customer sales are available for this year.")
        return
    st.dataframe(top_customers, width="stretch", hide_index=True)
    ctrend = data.get_monthly_customer_trend(
        tuple(top_customers["customer_id"]), year, categories, brands
    )
    _render_monthly_trend(
        ctrend, year, top_customers["customer_name"].tolist(), "customer_name"
    )
    download_csv(top_customers, f"top_customers_{year}.csv")


def _render_monthly_trend(
    trend: pd.DataFrame,
    year: int,
    names: list[str],
    name_col: str = "product_name",
) -> None:
    if trend.empty:
        st.info("No monthly trend is available.")
        return
    trend["month"] = pd.to_datetime(
        {"year": year, "month": trend["month_number"], "day": 1}
    )
    full_index = pd.MultiIndex.from_product(
        [pd.date_range(f"{year}-01-01", f"{year}-12-01", freq="MS"), names],
        names=["month", name_col],
    )
    trend = (
        trend.set_index(["month", name_col])["net_sales"]
        .reindex(full_index, fill_value=0)
        .reset_index()
    )
    fig = px.line(
        trend,
        x="month",
        y="net_sales",
        color=name_col,
        markers=True,
        title=f"Monthly Net Sales — Top Five ({year})",
        labels={"month": "Month", "net_sales": "Net Sales (₹)"},
    )
    fig.update_xaxes(tickformat="%b")
    fig.update_layout(hovermode="x unified")
    st.plotly_chart(
        fig,
        width="stretch",
        key=f"monthly_trend_{name_col}",
    )


def render_overview(filtered: pd.DataFrame, grain: str) -> None:
    st.subheader("Business Performance Overview")
    left, right = st.columns(2)
    with left:
        trend = make_trend(filtered, "net_sales", grain)
        fig = px.line(trend, x="Period", y="net_sales", markers=True)
        st.plotly_chart(fig, width="stretch", key="overview_trend")
    with right:
        cats = (
            filtered.groupby("product_type", as_index=False)["net_sales"]
            .sum()
            .sort_values("net_sales", ascending=False)
        )
        fig = px.pie(cats, names="product_type", values="net_sales", hole=0.42)
        st.plotly_chart(fig, width="stretch", key="overview_category_share")
    top = (
        filtered.groupby("product_name", as_index=False)["net_sales"]
        .sum()
        .nlargest(5, "net_sales")
    )
    fig = px.bar(top.sort_values("net_sales"), x="net_sales", y="product_name")
    st.plotly_chart(fig, width="stretch", key="overview_top_products")


def render_sales(filtered: pd.DataFrame, grain: str) -> None:
    st.subheader("Sales Analysis")
    metric = st.selectbox(
        "Choose trend metric",
        list(METRIC_LABELS),
        format_func=METRIC_LABELS.get,
        key="sales_metric",
    )
    fig = px.line(
        make_trend(filtered, metric, grain),
        x="Period",
        y=metric,
        markers=True,
        title=f"{METRIC_LABELS[metric]} by {grain}",
    )
    st.plotly_chart(fig, width="stretch", key="sales_metric_trend")
    fig = px.bar(
        make_category_trend(filtered, "net_sales", grain),
        x="Period",
        y="net_sales",
        color="product_type",
    )
    st.plotly_chart(fig, width="stretch", key="sales_category_trend")
    download_csv(make_trend(filtered, metric, grain), "sales_trend.csv")


def render_categories(filtered: pd.DataFrame, grain: str) -> None:
    st.subheader("Category Performance")
    cats = (
        filtered.groupby("product_type", as_index=False)
        .agg(
            net_sales=("net_sales", "sum"),
            units_sold=("units_sold", "sum"),
            product_profit=("product_profit", "sum"),
        )
        .sort_values("net_sales", ascending=False)
    )
    left, right = st.columns(2)
    with left:
        st.plotly_chart(
            px.pie(cats, names="product_type", values="net_sales", hole=0.35),
            width="stretch",
            key="category_share",
        )
    with right:
        st.plotly_chart(
            px.bar(
                cats.sort_values("net_sales"),
                x="net_sales",
                y="product_type",
                orientation="h",
            ),
            width="stretch",
            key="category_ranking",
        )
    chosen = st.selectbox(
        "Choose a category", sorted(filtered["product_type"].unique())
    )
    sub = filtered[filtered["product_type"] == chosen]
    st.plotly_chart(
        px.line(make_trend(sub, "net_sales", grain), x="Period", y="net_sales"),
        width="stretch",
        key="category_trend",
    )
    st.dataframe(cats, width="stretch", hide_index=True)
    download_csv(cats, "category_performance.csv")


def render_products(filtered: pd.DataFrame) -> None:
    st.subheader("Product Performance")
    products = filtered.groupby(
        ["product_id", "product_name", "product_type"], as_index=False
    ).agg(
        units_sold=("units_sold", "sum"),
        net_sales=("net_sales", "sum"),
        product_profit=("product_profit", "sum"),
    )
    left, right = st.columns(2)
    with left:
        top = products.sort_values(
            ["units_sold", "net_sales"], ascending=[False, False]
        ).head(10)
        st.plotly_chart(
            px.bar(
                top.sort_values("units_sold"),
                x="units_sold",
                y="product_name",
                orientation="h",
            ),
            width="stretch",
            key="product_units_ranking",
        )
    with right:
        st.plotly_chart(
            px.bar(
                products.nlargest(10, "net_sales").sort_values("net_sales"),
                x="net_sales",
                y="product_name",
                orientation="h",
            ),
            width="stretch",
            key="product_sales_ranking",
        )
    st.dataframe(
        products.sort_values("net_sales", ascending=False),
        width="stretch",
        hide_index=True,
    )
    download_csv(products, "product_performance.csv")


def render_brands(filtered: pd.DataFrame) -> None:
    st.subheader("Brand Performance")
    brands = (
        filtered.groupby("brand", as_index=False)
        .agg(
            net_sales=("net_sales", "sum"),
            units_sold=("units_sold", "sum"),
            product_profit=("product_profit", "sum"),
        )
        .sort_values("net_sales", ascending=False)
    )
    if not brands.empty:
        leader = brands.iloc[0]
        st.success(
            f"Top brand: {leader['brand']} with "
            f"{money(leader['net_sales'])} in net sales."
        )
    st.plotly_chart(
        px.bar(
            brands.sort_values("net_sales"),
            x="net_sales",
            y="brand",
            orientation="h",
        ),
        width="stretch",
        key="brand_ranking",
    )
    st.dataframe(brands, width="stretch", hide_index=True)
    download_csv(brands, "brand_performance.csv")


def render_customers(filtered: pd.DataFrame, grain: str) -> None:
    st.subheader("Customer Analytics")
    customers = (
        filtered.groupby(["customer_id", "customer_name"], as_index=False)
        .agg(
            net_sales=("net_sales", "sum"),
            orders=("order_id", "nunique"),
            units_sold=("units_sold", "sum"),
        )
        .sort_values("net_sales", ascending=False)
    )
    top = customers.head(10)
    st.plotly_chart(
        px.bar(
            top.sort_values("net_sales"),
            x="net_sales",
            y="customer_name",
            orientation="h",
        ),
        width="stretch",
        key="customer_ranking",
    )
    chosen = st.selectbox(
        "Select a customer", customers["customer_name"].head(20).tolist()
    )
    sub = filtered[filtered["customer_name"] == chosen]
    st.plotly_chart(
        px.line(make_trend(sub, "net_sales", grain), x="Period", y="net_sales"),
        width="stretch",
        key="customer_trend",
    )
    st.dataframe(customers, width="stretch", hide_index=True)
    download_csv(customers, "customer_performance.csv")


def render_areas(filtered: pd.DataFrame) -> None:
    st.subheader("Delivery Area Analysis")
    areas = (
        filtered.groupby("delivery_area", as_index=False)
        .agg(
            net_sales=("net_sales", "sum"),
            orders=("order_id", "nunique"),
            product_profit=("product_profit", "sum"),
        )
        .sort_values("net_sales", ascending=False)
    )
    if not areas.empty:
        st.success(
            f"Leading area: {areas.iloc[0]['delivery_area']} with "
            f"{money(areas.iloc[0]['net_sales'])} in net sales."
        )
    st.plotly_chart(
        px.bar(
            areas.sort_values("net_sales"),
            x="net_sales",
            y="delivery_area",
            orientation="h",
        ),
        width="stretch",
        key="area_ranking",
    )
    st.dataframe(areas, width="stretch", hide_index=True)
    download_csv(areas, "delivery_area_performance.csv")


def render_explorer(filtered: pd.DataFrame) -> None:
    st.subheader("Filtered Order Item Data")
    search = st.text_input("Search product, brand, or category")
    view = filtered.copy()
    if search:
        pattern = search.lower()
        mask = (
            view[["product_name", "brand", "product_type"]]
            .apply(
                lambda col: col.astype(str).str.contains(
                    pattern, case=False, na=False
                )
            )
            .any(axis=1)
        )
        view = view[mask]
    st.dataframe(view, width="stretch", hide_index=True)
    download_csv(view, "filtered_order_items.csv", "Download filtered data")


def render_daily_summary(start: date, end: date) -> None:
    st.subheader("Sales Summary")
    daily = fetch_period_summary(get_engine(), start, end)
    monthly = fetch_monthly_summary(get_engine(), start, end)
    left, right = st.columns(2)
    with left:
        st.markdown("**Per day**")
        st.dataframe(daily, width="stretch", hide_index=True)
    with right:
        st.markdown("**Per month**")
        st.dataframe(monthly, width="stretch", hide_index=True)
    download_csv(daily, "daily_sales_summary.csv")
    download_csv(monthly, "monthly_sales_summary.csv")
