"""Small UI helpers for the Streamlit dashboard."""

from __future__ import annotations

import pandas as pd
import streamlit as st

METRIC_LABELS = {
    "net_sales": "Net Sales (₹)",
    "units_sold": "Units Sold",
    "product_profit": "Product Profit (₹)",
}


def money(value: float) -> str:
    return f"₹{value:,.2f}"


def download_csv(
    data: pd.DataFrame, filename: str, label: str = "Download CSV"
) -> None:
    st.download_button(
        label=label,
        data=data.to_csv(index=False).encode("utf-8"),
        file_name=filename,
        mime="text/csv",
    )


def inject_styles() -> None:
    st.markdown(
        """
        <style>
            .block-container { padding-top: 1.5rem; padding-bottom: 2rem; }
            div[data-testid="stMetric"] {
                background: var(--secondary-background-color);
                padding: 18px; border-radius: 12px;
                border: 1px solid rgba(128,128,128,0.18);
            }
        </style>
        """,
        unsafe_allow_html=True,
    )
