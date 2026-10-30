"""
PeopleHub HRMS - Streamlit entry point.

    streamlit run app.py

Flow: sign-in (views/auth_view.py) -> role check -> employee portal (sidebar + top bar + page)
or the HR / Admin portal. Pages are chosen with st.session_state.current_page.
"""
import streamlit as st

st.set_page_config(page_title="PeopleHub", layout="wide", initial_sidebar_state="expanded")

from components.chatbot_widget import render_admin_assistant, render_ai_assistant, render_chat_widget  # noqa: E402
from utils.admin_layout import render_admin_shell  # noqa: E402
from utils.layout import render_shell  # noqa: E402
from utils.ui import ensure_state  # noqa: E402
from views.admin.announcements import render_admin_announcements, render_admin_holidays  # noqa: E402
from views.admin.attendance_ov import render_admin_attendance  # noqa: E402
from views.admin.dashboard import render_admin_dashboard  # noqa: E402
from views.admin.employees import render_admin_employees  # noqa: E402
from views.admin.leave_mgmt import render_admin_leave  # noqa: E402
from views.admin.payroll_mgmt import render_admin_payroll  # noqa: E402
from views.admin.reports import render_admin_reports  # noqa: E402
from views.admin.skill_match import render_admin_projects  # noqa: E402
from views.auth_view import render_auth_view  # noqa: E402
from views.employee.attendance import render_attendance  # noqa: E402
from views.employee.dashboard import render_employee_dashboard  # noqa: E402
from views.employee.leave import render_leave  # noqa: E402
from views.employee.payroll import render_payroll  # noqa: E402
from views.employee.skills import render_skills  # noqa: E402
from views.employee.updates import render_announcements, render_holidays  # noqa: E402

EMPLOYEE_PAGES = {
    "Dashboard": render_employee_dashboard,
    "Attendance": render_attendance,
    "Leave": render_leave,
    "Payroll": render_payroll,
    "CV & Skills": render_skills,
    "Announcements": render_announcements,
    "Holidays": render_holidays,
    "AI Assistant": render_ai_assistant,
}

ADMIN_PAGES = {
    "Overview": render_admin_dashboard,
    "Employees": render_admin_employees,
    "Attendance": render_admin_attendance,
    "Leave Requests": render_admin_leave,
    "Payroll": render_admin_payroll,
    "Projects": render_admin_projects,
    "Announcements": render_admin_announcements,
    "Holidays": render_admin_holidays,
    "Reports": render_admin_reports,
    "AI Assistant": render_admin_assistant,
}


def render_admin_portal():
    page = st.session_state.get("current_page", "Overview")
    if page not in ADMIN_PAGES:  # e.g. "Dashboard" set by the sign-in page
        page = st.session_state.current_page = "Overview"
    render_admin_shell(page)
    ADMIN_PAGES[page]()


def main():
    if not st.session_state.get("authenticated"):
        render_auth_view()
        return

    if st.session_state.get("user_role") == "HR / Admin":
        render_admin_portal()
        return

    ensure_state()
    page = st.session_state.get("current_page", "Dashboard")
    if page not in EMPLOYEE_PAGES:
        page = st.session_state.current_page = "Dashboard"

    render_shell(page)
    EMPLOYEE_PAGES[page]()
    render_chat_widget()


main()
