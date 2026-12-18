"""Local admin gate for the Streamlit analytics dashboard."""

from __future__ import annotations

import hmac
from typing import Final

import streamlit as st

from src.config import ADMIN_PASSWORD, ADMIN_USERNAME, APP_ENV

if APP_ENV == "production" and ADMIN_PASSWORD == "123456":
    raise RuntimeError(
        "ADMIN_PASSWORD must be set explicitly when APP_ENV=production."
    )

SESSION_KEY: Final = "admin_authenticated"


def valid_credentials(username: str, password: str) -> bool:
    """Check the local admin credentials."""
    return hmac.compare_digest(
        username, ADMIN_USERNAME
    ) and hmac.compare_digest(password, ADMIN_PASSWORD)


def require_login() -> bool:
    """Render the login form and return whether admin access is granted."""
    if st.session_state.get(SESSION_KEY, False):
        return True

    st.title("Admin Login")
    st.caption("Sign in to view food-delivery analytics.")
    with st.form("admin_login"):
        username = st.text_input("Username")
        password = st.text_input("Password", type="password")
        submitted = st.form_submit_button("Sign in")

    if submitted:
        if valid_credentials(username, password):
            st.session_state[SESSION_KEY] = True
            st.rerun()
        st.error("Invalid username or password")
    return False


def render_logout() -> None:
    """Show a sidebar logout control for signed-in admins."""
    if st.sidebar.button("Log out"):
        st.session_state[SESSION_KEY] = False
        st.rerun()
