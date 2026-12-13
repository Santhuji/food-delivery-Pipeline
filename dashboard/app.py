"""Streamlit dashboard for the food-delivery analytics project."""

from __future__ import annotations

from datetime import date

import pandas as pd
import plotly.express as px
import streamlit as st

from dashboard.queries import (
    fetch_best_seller,
    fetch_filter_options,
    fetch_monthly_product_trend,
    fetch_order_items,
    fetch_top_brands,
    fetch_top_products_for_year,
)
from dashboard.transforms import (
    PERIOD_HEADINGS,
    make_category_trend,
    make_trend,
    period_bounds,
    period_name,
)
from src.database import get_engine

METRIC_LABELS = {
    "net_sales": "Net Sales (₹)",
    "units_sold": "Units Sold",
    "product_profit": "Product Profit (₹)",
}

st.set_page_config(
    page_title="Food Delivery Analytics",
    page_icon="🍔",
    layout="wide",
)

st.markdown(
    """
    <style>
        .block-container {
            padding-top: 1.5rem;
            padding-bottom: 2rem;
        }
        div[data-testid="stMetric"] {
            background: var(--secondary-background-color);
            padding: 18px;
            border-radius: 12px;
            border: 1px solid rgba(128,128,128,0.18);
        }
    </style>
    """,
    unsafe_allow_html=True,
)

st.title("🍔 Food Delivery Analytics")
st.caption(
    "Sales intelligence | Product performance | Customer insights | Profitability"
)


@st.cache_data(ttl=60)
def cached_filter_options() -> tuple[date, date, list[str], list[str]]:
    """Cache the lightweight sidebar metadata query."""
    return fetch_filter_options(get_engine())


@st.cache_data(ttl=60)
def cached_order_items(
    start_date: date,
    end_date: date,
    categories: tuple[str, ...],
    brands: tuple[str, ...],
) -> pd.DataFrame:
    """Cache the filtered order-item query for one sidebar selection."""
    return fetch_order_items(
        get_engine(),
        start_date,
        end_date,
        categories,
        brands,
    )


@st.cache_data(ttl=60)
def cached_top_brands(
    start_date: date,
    end_date: date,
    categories: tuple[str, ...],
    brands: tuple[str, ...],
) -> pd.DataFrame:
    """Cache the FR-01 brand ranking."""
    return fetch_top_brands(
        get_engine(),
        start_date,
        end_date,
        categories,
        brands,
    )


@st.cache_data(ttl=60)
def cached_best_seller(
    start_date: date,
    end_date: date,
    categories: tuple[str, ...],
    brands: tuple[str, ...],
) -> pd.DataFrame:
    """Cache the FR-02 best-seller query."""
    return fetch_best_seller(
        get_engine(),
        start_date,
        end_date,
        categories,
        brands,
    )


@st.cache_data(ttl=60)
def cached_top_products(
    year: int,
    categories: tuple[str, ...],
    brands: tuple[str, ...],
) -> pd.DataFrame:
    """Cache the FR-03 top-five query."""
    return fetch_top_products_for_year(
        get_engine(),
        year,
        categories,
        brands,
    )


@st.cache_data(ttl=60)
def cached_monthly_trend(
    product_ids: tuple[int, ...],
    year: int,
    categories: tuple[str, ...],
    brands: tuple[str, ...],
) -> pd.DataFrame:
    """Cache the FR-03 monthly trend query."""
    return fetch_monthly_product_trend(
        get_engine(),
        product_ids,
        year,
        categories,
        brands,
    )


def money(value: float) -> str:
    """Format a number as Indian rupees."""
    return f"₹{value:,.2f}"


def download_csv(
    data: pd.DataFrame,
    filename: str,
    label: str = "Download CSV",
) -> None:
    """Render a CSV download button for a dataframe."""
    st.download_button(
        label=label,
        data=data.to_csv(index=False).encode("utf-8"),
        file_name=filename,
        mime="text/csv",
    )


try:
    min_date, max_date, category_options, brand_options = cached_filter_options()
except Exception as error:
    st.error(f"Could not load dashboard data: {error}")
    st.stop()

# -------------------- SIDEBAR FILTERS --------------------

st.sidebar.title("🎛️ Dashboard Controls")

grain = st.sidebar.radio(
    "Reporting period",
    ["Day", "Week", "Month", "Year"],
    horizontal=True,
    key="reporting_grain",
)

if grain == "Day":
    selected_date = st.sidebar.date_input(
        "Select day",
        value=max_date,
        min_value=min_date,
        max_value=max_date,
    )
    start_date = selected_date
    end_date = selected_date

elif grain == "Week":
    selected_date = st.sidebar.date_input(
        "Choose a date in the week",
        value=max_date,
        min_value=min_date,
        max_value=max_date,
    )
    start_date, end_date = period_bounds(selected_date, "Week")
    st.sidebar.caption(f"Week: {period_name(start_date, end_date, 'Week')}")

elif grain == "Month":
    months = pd.period_range(
        pd.Timestamp(min_date).to_period("M"),
        pd.Timestamp(max_date).to_period("M"),
        freq="M",
    )
    month_options = list(reversed(months))
    selected_month = st.sidebar.selectbox(
        "Select month",
        month_options,
        format_func=lambda value: value.strftime("%B %Y"),
    )
    start_date = selected_month.start_time.date()
    end_date = selected_month.end_time.date()

else:
    years = list(range(max_date.year, min_date.year - 1, -1))
    selected_year = st.sidebar.selectbox("Select year", years)
    start_date = date(selected_year, 1, 1)
    end_date = date(selected_year, 12, 31)

# Keep the selected period inside the available dataset range.
effective_start = max(start_date, min_date)
effective_end = min(end_date, max_date)

st.sidebar.divider()
st.sidebar.caption(f"Data available: {min_date:%d %b %Y} to {max_date:%d %b %Y}")

selected_categories = st.sidebar.multiselect(
    "Product categories",
    options=category_options,
    default=category_options,
)

selected_brands = st.sidebar.multiselect(
    "Brands",
    options=brand_options,
    default=brand_options,
)

if not selected_categories or not selected_brands:
    st.info("Select at least one category and one brand to continue.")
    st.stop()

filter_categories = tuple(selected_categories)
filter_brands = tuple(selected_brands)

try:
    filtered = cached_order_items(
        effective_start,
        effective_end,
        filter_categories,
        filter_brands,
    )
except Exception as error:
    st.error(f"Could not load filtered data: {error}")
    st.stop()

if filtered.empty:
    st.info("No records match the selected period and filters.")
    st.stop()

filtered["order_datetime"] = pd.to_datetime(filtered["order_datetime"])

# -------------------- HEADER AND KPIS --------------------

st.subheader(f"{PERIOD_HEADINGS[grain]} Report")
st.caption(f"Showing {effective_start:%d %b %Y} – {effective_end:%d %b %Y}")

net_sales = filtered["net_sales"].sum()
order_count = filtered["order_id"].nunique()
units_sold = filtered["units_sold"].sum()
product_profit = filtered["product_profit"].sum()
profit_margin = product_profit / net_sales * 100 if net_sales else 0

c1, c2, c3, c4 = st.columns(4)
c1.metric("💰 Net Sales", money(net_sales))
c2.metric("🧾 Orders", f"{order_count:,}")
c3.metric("📦 Units Sold", f"{units_sold:,.0f}")
c4.metric("📈 Product Profit", money(product_profit))

c5, c6, c7 = st.columns(3)
c5.metric("Profit Margin", f"{profit_margin:.2f}%")
c6.metric("Customers", f"{filtered['customer_id'].nunique():,}")
c7.metric(
    "Products Sold",
    f"{filtered.loc[filtered['units_sold'] > 0, 'product_id'].nunique():,}",
)

st.divider()

# -------------------- DASHBOARD SECTIONS --------------------

tabs = st.tabs(
    [
        "🎯 Key Insights",
        "🏠 Overview",
        "📊 Sales & Trends",
        "🥗 Categories",
        "🏆 Products",
        "🏷️ Brands",
        "👥 Customers",
        "📍 Delivery Areas",
        "📋 Data Explorer",
    ]
)

# 0. REQUIREMENT-FOCUSED KEY INSIGHTS
with tabs[0]:
    st.subheader("Key Insights")
    st.caption(
        "These panels answer the current-week/month/year questions "
        "independently of the sidebar period."
    )

    today = date.today()
    reference_date = min(max(today, min_date), max_date)

    # FR-01: top brand for the current month, with net sales and units.
    st.markdown("### FR-01 — Top brand for the month")
    month_start, month_end = period_bounds(reference_date, "Month")
    current_month = period_bounds(today, "Month") == (month_start, month_end)
    month_note = "current month" if current_month else "latest available month"
    st.caption(f"{period_name(month_start, month_end, 'Month')} ({month_note})")

    month_brands = cached_top_brands(
        month_start,
        month_end,
        filter_categories,
        filter_brands,
    )

    if month_brands.empty:
        st.info("No brand sales are available for this month.")
    else:
        leader = month_brands.iloc[0]
        brand_col, sales_col, units_col = st.columns(3)
        brand_col.metric("Top brand", str(leader["brand"]))
        sales_col.metric("Net sales", money(leader["net_sales"]))
        units_col.metric("Units sold", f"{leader['units_sold']:,.0f}")
        st.dataframe(month_brands, width="stretch", hide_index=True)
        download_csv(month_brands, "top_brands_current_month.csv")

    # FR-02: best-selling product by units for the week, month and year.
    st.markdown("### FR-02 — Best-selling product by units")
    st.caption(
        "Week, month and year are shown together so the user does not have "
        "to change the sidebar period."
    )

    period_columns = st.columns(3)
    seller_rows: list[dict[str, object]] = []

    for column, period_grain in zip(
        period_columns,
        ("Week", "Month", "Year"),
        strict=True,
    ):
        period_start, period_end = period_bounds(reference_date, period_grain)
        best_seller = cached_best_seller(
            period_start,
            period_end,
            filter_categories,
            filter_brands,
        )
        label = {
            "Week": "This week",
            "Month": "This month",
            "Year": "This year",
        }[period_grain]

        with column:
            st.markdown(f"**{label}**")
            st.caption(period_name(period_start, period_end, period_grain))

            if best_seller.empty:
                st.info("No sales in this period.")
                continue

            row = best_seller.iloc[0]
            st.metric(str(row["product_name"]), f"{row['units_sold']:,.0f} units")
            st.caption(f"{money(row['net_sales'])} net sales")
            seller_rows.append(
                {
                    "Period": label,
                    "Product": row["product_name"],
                    "Units": row["units_sold"],
                    "Net Sales": row["net_sales"],
                }
            )

    if seller_rows:
        seller_table = pd.DataFrame(seller_rows)
        st.dataframe(seller_table, width="stretch", hide_index=True)
        download_csv(seller_table, "best_sellers_week_month_year.csv")

    st.caption("Ties are broken by net sales, then product name.")

    # FR-03: top five products by net sales for a year, with monthly trends.
    st.markdown("### FR-03 — Top five products for a year")
    year_options = list(range(max_date.year, min_date.year - 1, -1))
    default_year = (
        reference_date.year if reference_date.year in year_options else year_options[0]
    )
    selected_year = st.selectbox(
        "Choose a year for the product trend",
        year_options,
        index=year_options.index(default_year),
        key="fr03_year",
    )

    top_products = cached_top_products(
        selected_year,
        filter_categories,
        filter_brands,
    )

    if top_products.empty:
        st.info("No product sales are available for this year.")
    else:
        ranked_products = top_products.copy()
        ranked_products.insert(0, "Rank", range(1, len(ranked_products) + 1))
        st.dataframe(
            ranked_products,
            width="stretch",
            hide_index=True,
        )

        fig = px.bar(
            top_products.sort_values("net_sales"),
            x="net_sales",
            y="product_name",
            orientation="h",
            title=f"Top Five Products by Net Sales — {selected_year}",
            labels={"net_sales": "Net Sales (₹)", "product_name": "Product"},
        )
        st.plotly_chart(fig, width="stretch")

        product_ids = tuple(top_products["product_id"].tolist())
        trend = cached_monthly_trend(
            product_ids,
            selected_year,
            filter_categories,
            filter_brands,
        )

        if trend.empty:
            st.info("No monthly trend is available for these products.")
        else:
            trend["month"] = pd.to_datetime(
                {
                    "year": selected_year,
                    "month": trend["month_number"],
                    "day": 1,
                }
            )
            months = pd.date_range(
                f"{selected_year}-01-01",
                f"{selected_year}-12-01",
                freq="MS",
            )
            full_index = pd.MultiIndex.from_product(
                [months, top_products["product_name"].tolist()],
                names=["month", "product_name"],
            )
            trend = (
                trend.set_index(["month", "product_name"])["net_sales"]
                .reindex(full_index, fill_value=0)
                .reset_index()
            )

            fig = px.line(
                trend,
                x="month",
                y="net_sales",
                color="product_name",
                markers=True,
                title=(f"Monthly Net Sales — Top Five Products ({selected_year})"),
                labels={
                    "month": "Month",
                    "net_sales": "Net Sales (₹)",
                    "product_name": "Product",
                },
            )
            fig.update_xaxes(tickformat="%b")
            fig.update_layout(hovermode="x unified")
            st.plotly_chart(fig, width="stretch")

        download_csv(top_products, f"top_products_{selected_year}.csv")

# 1. OVERVIEW
with tabs[1]:
    st.subheader("Business Performance Overview")

    left, right = st.columns(2)

    with left:
        trend = make_trend(filtered, "net_sales", grain)
        fig = px.line(
            trend,
            x="Period",
            y="net_sales",
            markers=True,
            title=f"Net Sales Trend — {grain}",
            labels={"net_sales": "Net Sales (₹)"},
        )
        fig.update_layout(hovermode="x unified")
        st.plotly_chart(fig, width="stretch")

    with right:
        category_sales = (
            filtered.groupby("product_type", as_index=False)["net_sales"]
            .sum()
            .sort_values("net_sales", ascending=False)
        )
        fig = px.pie(
            category_sales,
            names="product_type",
            values="net_sales",
            hole=0.42,
            title="Net Sales Share by Category",
        )
        fig.update_traces(
            textposition="inside",
            textinfo="percent+label",
            hovertemplate=(
                "%{label}<br>Sales: ₹%{value:,.2f}<br>Share: %{percent}<extra></extra>"
            ),
        )
        st.plotly_chart(fig, width="stretch")

    st.subheader("Top Products by Net Sales")
    top_products = (
        filtered.groupby("product_name", as_index=False)["net_sales"]
        .sum()
        .sort_values("net_sales", ascending=False)
        .head(5)
    )
    fig = px.bar(
        top_products.sort_values("net_sales"),
        x="net_sales",
        y="product_name",
        orientation="h",
        title="Top 5 Products",
    )
    st.plotly_chart(fig, width="stretch")

# 2. SALES AND TRENDS
with tabs[2]:
    st.subheader("Sales Analysis")

    metric_choice = st.selectbox(
        "Choose trend metric",
        list(METRIC_LABELS),
        format_func=METRIC_LABELS.get,
        key="sales_metric",
    )

    trend = make_trend(filtered, metric_choice, grain)
    fig = px.line(
        trend,
        x="Period",
        y=metric_choice,
        markers=True,
        title=f"{METRIC_LABELS[metric_choice]} by {grain}",
    )
    st.plotly_chart(fig, width="stretch")

    st.subheader("Sales by Product Category")
    category_trend = make_category_trend(filtered, "net_sales", grain)
    fig = px.bar(
        category_trend,
        x="Period",
        y="net_sales",
        color="product_type",
        title="Category Sales Trend",
        labels={
            "net_sales": "Net Sales (₹)",
            "product_type": "Category",
        },
    )
    st.plotly_chart(fig, width="stretch")

    download_csv(trend, "sales_trend.csv")

# 3. CATEGORY ANALYSIS
with tabs[3]:
    st.subheader("Category Performance")

    category_sales = (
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
        fig = px.pie(
            category_sales,
            names="product_type",
            values="net_sales",
            hole=0.35,
            title="Sales Share — All Categories",
        )
        fig.update_traces(textinfo="percent+label")
        st.plotly_chart(fig, width="stretch")

    with right:
        fig = px.bar(
            category_sales.sort_values("net_sales"),
            x="net_sales",
            y="product_type",
            orientation="h",
            color="product_type",
            title="Net Sales by Category",
            labels={"net_sales": "Net Sales (₹)"},
        )
        st.plotly_chart(fig, width="stretch")

    st.subheader("Individual Category Analysis")
    chosen_category = st.selectbox(
        "Choose a category",
        sorted(filtered["product_type"].unique()),
        key="category_detail",
    )

    category_df = filtered[filtered["product_type"] == chosen_category]
    category_trend = make_trend(category_df, "net_sales", grain)

    left, right = st.columns(2)
    with left:
        fig = px.line(
            category_trend,
            x="Period",
            y="net_sales",
            markers=True,
            title=f"{chosen_category} — Net Sales Trend",
        )
        st.plotly_chart(fig, width="stretch")

    with right:
        products_in_category = (
            category_df.groupby("product_name", as_index=False)["net_sales"]
            .sum()
            .sort_values("net_sales", ascending=False)
        )
        fig = px.pie(
            products_in_category,
            names="product_name",
            values="net_sales",
            title=f"{chosen_category} — Product Sales Share",
        )
        st.plotly_chart(fig, width="stretch")

    st.dataframe(category_sales, width="stretch", hide_index=True)
    download_csv(category_sales, "category_performance.csv")

# 4. PRODUCTS
with tabs[4]:
    st.subheader("Product Performance")

    product_summary = filtered.groupby(
        ["product_id", "product_name", "product_type"],
        as_index=False,
    ).agg(
        units_sold=("units_sold", "sum"),
        net_sales=("net_sales", "sum"),
        product_profit=("product_profit", "sum"),
    )

    left, right = st.columns(2)

    with left:
        top_units = product_summary.sort_values(
            ["units_sold", "net_sales"],
            ascending=[False, False],
        ).head(10)
        fig = px.bar(
            top_units.sort_values("units_sold"),
            x="units_sold",
            y="product_name",
            orientation="h",
            color="product_type",
            title="Top Products by Units Sold",
        )
        st.plotly_chart(fig, width="stretch")

    with right:
        top_sales = product_summary.nlargest(10, "net_sales")
        fig = px.bar(
            top_sales.sort_values("net_sales"),
            x="net_sales",
            y="product_name",
            orientation="h",
            title="Top Products by Net Sales",
        )
        st.plotly_chart(fig, width="stretch")

    st.subheader("Product Sales Distribution")
    fig = px.pie(
        product_summary[product_summary["net_sales"] > 0],
        names="product_name",
        values="net_sales",
        title="Product Share of Net Sales",
    )
    st.plotly_chart(fig, width="stretch")

    st.dataframe(
        product_summary.sort_values("net_sales", ascending=False),
        width="stretch",
        hide_index=True,
    )
    download_csv(product_summary, "product_performance.csv")

# 5. BRANDS
with tabs[5]:
    st.subheader("Brand Performance")

    brand_summary = (
        filtered.groupby("brand", as_index=False)
        .agg(
            net_sales=("net_sales", "sum"),
            units_sold=("units_sold", "sum"),
            product_profit=("product_profit", "sum"),
        )
        .sort_values("net_sales", ascending=False)
    )

    if not brand_summary.empty:
        leader = brand_summary.iloc[0]
        st.success(
            f"Top brand in the selected period: {leader['brand']} "
            f"with {money(leader['net_sales'])} in net sales."
        )

    left, right = st.columns(2)
    with left:
        fig = px.bar(
            brand_summary.sort_values("net_sales"),
            x="net_sales",
            y="brand",
            orientation="h",
            title="Brand Net Sales",
        )
        st.plotly_chart(fig, width="stretch")

    with right:
        fig = px.pie(
            brand_summary,
            names="brand",
            values="net_sales",
            hole=0.4,
            title="Brand Sales Share",
        )
        st.plotly_chart(fig, width="stretch")

    st.dataframe(brand_summary, width="stretch", hide_index=True)
    download_csv(brand_summary, "brand_performance.csv")

# 6. CUSTOMERS
with tabs[6]:
    st.subheader("Customer Analytics")

    customer_summary = (
        filtered.groupby("customer_id", as_index=False)
        .agg(
            net_sales=("net_sales", "sum"),
            orders=("order_id", "nunique"),
            units_sold=("units_sold", "sum"),
        )
        .sort_values("net_sales", ascending=False)
    )

    top_customers = customer_summary.head(10)
    fig = px.bar(
        top_customers.sort_values("net_sales"),
        x="net_sales",
        y="customer_id",
        orientation="h",
        title="Top 10 Customers by Net Sales",
    )
    st.plotly_chart(fig, width="stretch")

    st.subheader("Customer Sales Trend")
    customer_ids = customer_summary["customer_id"].head(20).tolist()
    chosen_customer = st.selectbox(
        "Select a customer ID",
        customer_ids,
        key="customer_detail",
    )
    customer_df = filtered[filtered["customer_id"] == chosen_customer]
    customer_trend = make_trend(customer_df, "net_sales", grain)

    fig = px.line(
        customer_trend,
        x="Period",
        y="net_sales",
        markers=True,
        title=f"Customer {chosen_customer} — Sales Trend",
    )
    st.plotly_chart(fig, width="stretch")

    st.dataframe(customer_summary, width="stretch", hide_index=True)
    download_csv(customer_summary, "customer_performance.csv")

# 7. DELIVERY AREAS
with tabs[7]:
    st.subheader("Delivery Area Analysis")

    area_summary = (
        filtered.groupby("delivery_area", as_index=False)
        .agg(
            net_sales=("net_sales", "sum"),
            orders=("order_id", "nunique"),
            product_profit=("product_profit", "sum"),
        )
        .sort_values("net_sales", ascending=False)
    )

    if not area_summary.empty:
        leader = area_summary.iloc[0]
        st.success(
            f"Leading delivery area: {leader['delivery_area']} "
            f"with {money(leader['net_sales'])} in net sales."
        )

    left, right = st.columns(2)
    with left:
        fig = px.bar(
            area_summary.sort_values("net_sales"),
            x="net_sales",
            y="delivery_area",
            orientation="h",
            title="Net Sales by Delivery Area",
        )
        st.plotly_chart(fig, width="stretch")

    with right:
        fig = px.pie(
            area_summary,
            names="delivery_area",
            values="net_sales",
            title="Delivery Area Sales Share",
        )
        st.plotly_chart(fig, width="stretch")

    st.dataframe(area_summary, width="stretch", hide_index=True)
    download_csv(area_summary, "delivery_area_performance.csv")

# 8. DATA EXPLORER
with tabs[8]:
    st.subheader("Filtered Order Item Data")
    st.caption("The rows shown are order items, not unique orders.")

    search = st.text_input("Search product, brand, or category")
    view_df = filtered.copy()

    if search:
        mask = (
            view_df["product_name"]
            .astype(str)
            .str.contains(search, case=False, na=False)
            | view_df["brand"].astype(str).str.contains(search, case=False, na=False)
            | view_df["product_type"]
            .astype(str)
            .str.contains(search, case=False, na=False)
        )
        view_df = view_df[mask]

    st.dataframe(view_df, width="stretch", hide_index=True)
    download_csv(
        view_df,
        "filtered_order_items.csv",
        "Download filtered data",
    )

st.divider()
st.caption(
    "Currency: INR (₹). Cancelled orders are excluded by the "
    "order_item_metrics view. Units sold are counted for delivered orders. "
    "Product profit charges cost only for delivered orders, and returned "
    "orders are measured after refunds."
)
