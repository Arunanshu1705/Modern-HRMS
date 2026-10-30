"""
Authentication Service for PeopleHub HRMS.
Supports both remote FastAPI JWT authentication and Figma demo credentials.
"""
import streamlit as st
from services.api_client import client

DEMO_ADMIN_CREDENTIALS = {
    "Pabitra": "Pabi",
    "Arunanshu": "Arun",
    "admin": "admin123"
}

DEMO_EMPLOYEE_CREDENTIALS = {
    "PH-2048": "PeopleHub",
    "john.doe": "password123"
}

def authenticate_user(role_type: str, user_id: str, password: str) -> tuple[bool, str]:
    """
    Attempts to authenticate the user.
    Returns (success: bool, message: str).
    """
    if not user_id or not password:
        return False, "Please enter both User ID and Password."

    # Try backend authentication if available
    if client.is_backend_online():
        try:
            res = client.post("/api/auth/login", {"user_id": user_id, "password": password})
            if res and res.status_code == 200:
                data = res.json()
                st.session_state.authenticated = True
                st.session_state.token = data.get("access_token")
                st.session_state.user_id = data.get("user_id")
                backend_role = data.get("role", "").capitalize()
                st.session_state.user_role = "Admin" if "admin" in backend_role.lower() else "Employee"
                return True, "Login successful via Backend API!"
        except Exception:
            pass # Fall back to local validation

    # Local Demo Credential Validation (matching Figma design requirement)
    if role_type == "HR / Admin":
        if user_id in DEMO_ADMIN_CREDENTIALS and DEMO_ADMIN_CREDENTIALS[user_id] == password:
            st.session_state.authenticated = True
            st.session_state.user_role = "Admin"
            st.session_state.user_id = user_id
            st.session_state.user_name = "Pabitra Kumar Pradhan" if user_id == "Pabitra" else ("Arunanshu Das" if user_id == "Arunanshu" else "Administrator")
            return True, f"Welcome, {st.session_state.user_name}! Logged in as HR / Admin."
        else:
            return False, "Invalid HR / Admin credentials. Please check User ID and Password."

    elif role_type == "Employee":
        if user_id in DEMO_EMPLOYEE_CREDENTIALS and DEMO_EMPLOYEE_CREDENTIALS[user_id] == password:
            st.session_state.authenticated = True
            st.session_state.user_role = "Employee"
            st.session_state.user_id = user_id
            st.session_state.user_name = "Arunanshu Das (PH-2048)" if user_id == "PH-2048" else "John Doe"
            return True, f"Welcome, {st.session_state.user_name}! Logged in as Employee."
        else:
            return False, "Invalid Employee credentials. Please check User ID and Password."

    return False, "Invalid role selection or credentials."

def logout():
    """Logs the user out and clears session state."""
    st.session_state.authenticated = False
    st.session_state.user_role = None
    st.session_state.user_id = None
    st.session_state.token = None
    st.session_state.current_page = "Dashboard"
    st.rerun()
