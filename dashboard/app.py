"""Streamlit entry point for the food-delivery analytics dashboard."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from dashboard import auth, data, sections

if not auth.require_login():
    st.stop()
auth.render_logout()
sections.render_page_header()

try:
    min_date, max_date, categories, brands = data.get_filter_options()
except Exception as error:
    st.error(f"Could not load dashboard data: {error}")
    st.stop()

start, end, grain, cats, selected_brands = sections.setup_sidebar(
    min_date, max_date, categories, brands
)
if not cats or not selected_brands:
    st.info("Select at least one category and one brand to continue.")
    st.stop()

try:
    filtered = data.get_order_items(start, end, cats, selected_brands)
except Exception as error:
    st.error(f"Could not load filtered data: {error}")
    st.stop()
if filtered.empty:
    st.info("No records match the selected period and filters.")
    st.stop()

filtered["order_datetime"] = pd.to_datetime(filtered["order_datetime"])
sections.render_header(filtered, start, end, grain)
sections.render_tabs(
    filtered,
    start,
    end,
    grain,
    min_date,
    max_date,
    cats,
    selected_brands,
)
