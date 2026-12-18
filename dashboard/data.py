"""Cached dashboard data access."""

from __future__ import annotations

from datetime import date

import pandas as pd
import streamlit as st

from dashboard.queries import (
    fetch_best_seller,
    fetch_filter_options,
    fetch_monthly_customer_trend,
    fetch_monthly_product_trend,
    fetch_order_items,
    fetch_top_brands,
    fetch_top_customers_for_year,
    fetch_top_products_for_year,
)
from src.database import get_engine


@st.cache_data(ttl=60)
def get_filter_options() -> tuple[date, date, list[str], list[str]]:
    return fetch_filter_options(get_engine())


@st.cache_data(ttl=60)
def get_order_items(
    start: date, end: date, categories: tuple[str, ...], brands: tuple[str, ...]
) -> pd.DataFrame:
    return fetch_order_items(get_engine(), start, end, categories, brands)


@st.cache_data(ttl=60)
def get_top_brands(
    start: date, end: date, categories: tuple[str, ...], brands: tuple[str, ...]
) -> pd.DataFrame:
    return fetch_top_brands(get_engine(), start, end, categories, brands)


@st.cache_data(ttl=60)
def get_best_seller(
    start: date, end: date, categories: tuple[str, ...], brands: tuple[str, ...]
) -> pd.DataFrame:
    return fetch_best_seller(get_engine(), start, end, categories, brands)


@st.cache_data(ttl=60)
def get_top_products(
    year: int, categories: tuple[str, ...], brands: tuple[str, ...]
) -> pd.DataFrame:
    return fetch_top_products_for_year(get_engine(), year, categories, brands)


@st.cache_data(ttl=60)
def get_monthly_trend(
    product_ids: tuple[int, ...],
    year: int,
    categories: tuple[str, ...],
    brands: tuple[str, ...],
) -> pd.DataFrame:
    return fetch_monthly_product_trend(
        get_engine(), product_ids, year, categories, brands
    )


@st.cache_data(ttl=60)
def get_top_customers(
    year: int, categories: tuple[str, ...], brands: tuple[str, ...]
) -> pd.DataFrame:
    return fetch_top_customers_for_year(get_engine(), year, categories, brands)


@st.cache_data(ttl=60)
def get_monthly_customer_trend(
    customer_ids: tuple[int, ...],
    year: int,
    categories: tuple[str, ...],
    brands: tuple[str, ...],
) -> pd.DataFrame:
    return fetch_monthly_customer_trend(
        get_engine(), customer_ids, year, categories, brands
    )
