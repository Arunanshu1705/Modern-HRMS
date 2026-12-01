"""
Sign-in, registration and sign-out. Credentials are only ever checked by the backend.
"""
import streamlit as st

from services.api_client import EXPIRED_KEY, ApiError, send

HR_PORTAL, EMPLOYEE_PORTAL = "HR / Admin", "Employee"
START_PAGE = {HR_PORTAL: "Overview", EMPLOYEE_PORTAL: "Dashboard"}


def authenticate_user(portal: str, user_id: str, password: str) -> tuple[bool, str]:
    """Sign in. The backend decides the role: the HR portal needs an admin account, while HR staff may
    also open the employee portal for their own attendance, leave and payslips."""
    if not user_id or not password:
        return False, "Please enter both User ID and Password."
    try:
        data = send("POST", "/auth/login", {"user_id": user_id, "password": password})
    except ApiError as exc:
        return False, str(exc)
    if portal == HR_PORTAL and data["role"] != "admin":
        return False, "This account does not have HR / Admin access."
    if portal == EMPLOYEE_PORTAL and not data.get("employee_id"):
        return False, "This account is not linked to an employee profile. Sign in as HR / Admin."
    logout()  # nothing from a previous user may survive in this browser session
    st.session_state.update(
        authenticated=True,
        token=data["access_token"],
        user_id=data["user_id"],
        user_name=data.get("full_name") or data["user_id"],
        user_role=portal,
        employee_id=data.get("employee_id"),
        current_page=START_PAGE[portal],
    )
    return True, ""


def register_user(employee_code: str, email: str, user_id: str, password: str) -> tuple[bool, str]:
    """Ask for a login. HR has to approve it."""
    try:
        data = send("POST", "/auth/register", {
            "employee_code": employee_code, "email": email, "user_id": user_id, "password": password,
        })
    except ApiError as exc:
        return False, str(exc)
    return True, data["message"]


def logout() -> None:
    """Forget everything about the signed-in user."""
    for key in list(st.session_state.keys()):
        del st.session_state[key]


def end_expired_session() -> bool:
    """Sign out when the backend rejected the token. Returns True when that happened."""
    if not st.session_state.get(EXPIRED_KEY):
        return False
    logout()
    st.session_state["auth_notice"] = "Your session has ended. Please sign in again."
    return True
