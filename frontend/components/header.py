"""
Global Header Component for PeopleHub HRMS.
Displays page titles, role badges, current date, and system status indicator.
"""
import streamlit as st
from datetime import datetime
from utils.formatting import render_badge

def render_header(page_title: str, subtitle: str = ""):
    """Renders a modern header banner on top of the page."""
    user_name = st.session_state.get("user_name") or st.session_state.get("user_id", "User")
    user_role = st.session_state.get("user_role", "Guest")
    badge_type = "purple" if user_role == "Admin" else "info"

    col_title, col_user = st.columns([3, 1.2])

    with col_title:
        st.markdown(f"## {page_title}")
        if subtitle:
            st.markdown(f"<p style='color: #6b7280; margin-top: -12px; margin-bottom: 12px;'>{subtitle}</p>", unsafe_allow_html=True)

    with col_user:
        current_time_str = datetime.now().strftime("%a, %d %b %Y")
        role_label = "HR / Admin" if user_role == "Admin" else "Employee"
        st.markdown(f"""
        <div style="text-align: right; background: #f9fafb; padding: 0.5rem 0.8rem; border-radius: 8px; border: 1px solid #e5e7eb;">
            <div style="font-size: 0.85rem; font-weight: 600; color: #1f2937;">👤 {user_name}</div>
            <div style="font-size: 0.75rem; color: #6b7280; margin-top: 2px;">
                {render_badge(role_label, badge_type)} &nbsp; • &nbsp; <span>{current_time_str}</span>
            </div>
        </div>
        """, unsafe_allow_html=True)

    st.markdown("<hr style='margin-top: 6px; margin-bottom: 20px; border: 0; border-top: 1px solid #e5e7eb;'>", unsafe_allow_html=True)
