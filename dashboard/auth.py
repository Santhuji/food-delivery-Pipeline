"""Backend-backed admin gate for the Streamlit analytics dashboard.

Admin identity comes from the same ``app_users`` table and login endpoint as
the storefront. The storefront hands over a short-lived, single-use code; this
module exchanges it for a verified admin session without putting a bearer
token in the browser address bar.
"""

from __future__ import annotations

import json
import urllib.error
import urllib.request
from typing import Any, Final

import streamlit as st

from src.config import API_BASE_URL

SESSION_KEY: Final = "admin_authenticated"
TOKEN_KEY: Final = "admin_access_token"
USER_KEY: Final = "admin_user"
ADMIN_ROLE: Final = "admin"


def _post(path: str, body: dict[str, str]) -> tuple[int, dict[str, Any]]:
    """Call an authentication endpoint and return its status and JSON body."""
    request = urllib.request.Request(
        f"{API_BASE_URL}{path}",
        data=json.dumps(body).encode(),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=10) as response:
            return response.status, json.loads(response.read())
    except urllib.error.HTTPError as error:
        try:
            return error.code, json.loads(error.read())
        except (ValueError, TypeError):
            return error.code, {"detail": "Authentication request failed"}
    except (urllib.error.URLError, TimeoutError, OSError):
        return 0, {"detail": f"Cannot reach the API at {API_BASE_URL}"}


def _activate_session(token: str, user: dict[str, Any]) -> None:
    st.session_state[TOKEN_KEY] = token
    st.session_state[USER_KEY] = user
    st.session_state[SESSION_KEY] = True


def exchange_login_code(code: str) -> bool:
    """Redeem the one-time code created by the storefront login."""
    status, result = _post("/api/auth/exchange", {"code": code})
    if status != 200 or result.get("role") != ADMIN_ROLE:
        return False
    token = str(result.get("access_token", ""))
    user = result.get("user")
    if not token or not isinstance(user, dict):
        return False
    _activate_session(token, user)
    return True


def authenticate_admin(username: str, password: str) -> tuple[bool, str]:
    """Authenticate through the shared backend and open an admin session."""
    status, result = _post(
        "/api/auth/login",
        {"username": username.strip(), "password": password},
    )
    if status != 200:
        detail = str(result.get("detail", "Invalid username or password"))
        return False, detail
    if result.get("role") != ADMIN_ROLE or not result.get("exchange_code"):
        return False, "Use an admin account to open analytics."
    if exchange_login_code(str(result["exchange_code"])):
        return True, ""
    return False, "Admin session could not be verified."


def require_login() -> bool:
    """Render the login gate and return whether admin access is granted."""
    if st.session_state.get(SESSION_KEY, False):
        return True

    code = st.query_params.get("code")
    if code:
        granted = exchange_login_code(str(code))
        st.query_params.clear()
        if granted:
            st.rerun()
        st.error("That admin sign-in link is invalid or has expired.")

    st.title("Admin Login")
    st.caption(
        "Use the same account you use for the storefront. Admin accounts "
        "are opened here automatically after sign-in."
    )
    with st.form("admin_login"):
        username = st.text_input("Username")
        password = st.text_input("Password", type="password")
        submitted = st.form_submit_button("Sign in")

    if submitted:
        granted, detail = authenticate_admin(username, password)
        if granted:
            st.rerun()
        st.error(detail)
    return False


def render_logout() -> None:
    """Show a sidebar logout control for signed-in admins."""
    if st.sidebar.button("Log out"):
        st.session_state[SESSION_KEY] = False
        st.session_state.pop(TOKEN_KEY, None)
        st.session_state.pop(USER_KEY, None)
        st.rerun()
