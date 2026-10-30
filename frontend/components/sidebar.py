
"""
PeopleHub HRMS — Sidebar Navigation
Role-based navigation with custom PeopleHub styling.
"""

import streamlit as st
from services.auth_service import logout
from utils.session import get_current_user_name


def render_sidebar() -> str:
    user_name = get_current_user_name() or "User"
    user_role = st.session_state.get("user_role", "Employee")

    # Preserve routing names used by app.py
    if user_role == "Admin":
        pages = [
            "📊 Dashboard",
            "👥 Employee Directory",
            "⏱️ Attendance Overview",
            "📅 Leave Management",
            "💼 Payroll Management",
            "🎯 Skill Matcher",
            "📢 Announcements & Holidays",
            "📈 Reports & Analytics",
        ]
    else:
        pages = [
            "📊 Dashboard",
            "⏱️ Attendance & Check-in",
            "📅 Leave Application",
            "💼 Payroll / Payslips",
            "📂 CV & Skills",
            "📢 Company Updates & Calendar",
        ]

    current_page = st.session_state.get("current_page", pages[0])

    if current_page not in pages:
        current_page = pages[0]

    # --------------------------------------------------
    # SIDEBAR STYLES
    # --------------------------------------------------
    st.markdown(
        """
        <style>
        /* Sidebar background */
        section[data-testid="stSidebar"] {
            background: linear-gradient(
                180deg,
                #0d2039 0%,
                #0a1930 55%,
                #101b38 100%
            );
            border-right: 1px solid rgba(255,255,255,0.06);
        }

        section[data-testid="stSidebar"] > div {
            padding: 1.35rem 1rem 1rem 1rem;
        }

        /* General sidebar text */
        section[data-testid="stSidebar"] * {
            font-family: Inter, -apple-system, BlinkMacSystemFont,
                         "Segoe UI", sans-serif;
        }

        /* PeopleHub brand */
        .ph-brand {
            display: flex;
            align-items: center;
            gap: 12px;
            padding: 6px 5px 27px 5px;
        }

        .ph-brand-icon {
            width: 44px;
            height: 44px;
            min-width: 44px;
            border-radius: 14px;
            background: linear-gradient(135deg, #4385ff, #7144f5);
            display: flex;
            align-items: center;
            justify-content: center;
            color: white;
            font-size: 25px;
            font-weight: 800;
            box-shadow: 0 8px 22px rgba(76, 92, 255, .24);
        }

        .ph-brand-name {
            color: #ffffff;
            font-size: 21px;
            font-weight: 750;
            letter-spacing: -0.7px;
            line-height: 1.2;
        }

        .ph-brand-tagline {
            color: #8faed7;
            font-size: 10px;
            letter-spacing: 1.1px;
            margin-top: 5px;
        }

        .ph-section-label {
            color: #6d8eb8;
            font-size: 11px;
            font-weight: 750;
            letter-spacing: 1.5px;
            text-transform: uppercase;
            margin: 8px 0 12px 5px;
        }

        /* Navigation buttons */
        section[data-testid="stSidebar"] div.stButton > button {
            width: 100%;
            min-height: 45px;
            border: 1px solid transparent;
            border-radius: 12px;
            background: transparent;
            color: #a8bfdc;
            font-size: 14px;
            font-weight: 550;
            text-align: left;
            padding: 9px 12px;
            margin: 0 0 5px 0;
            box-shadow: none;
            transition: background .18s ease, color .18s ease;
        }

        section[data-testid="stSidebar"] div.stButton > button:hover {
            background: rgba(255,255,255,.075);
            color: #ffffff;
            border-color: rgba(255,255,255,.05);
        }

        /* AI Assistant promotional card */
        .ph-help-card {
            position: relative;
            overflow: hidden;
            margin-top: 22px;
            padding: 17px 15px 15px 15px;
            border-radius: 17px;
            border: 1px solid rgba(135,163,255,.14);
            background: linear-gradient(
                140deg,
                #1b3156 0%,
                #19294d 65%,
                #282c68 100%
            );
        }

        .ph-help-icon {
            display: flex;
            align-items: center;
            justify-content: center;
            width: 40px;
            height: 40px;
            border-radius: 12px;
            background: linear-gradient(135deg, #6295ff, #8a4df4);
            color: white;
            font-size: 20px;
            margin-bottom: 15px;
        }

        .ph-help-title {
            color: #ffffff;
            font-size: 14px;
            font-weight: 750;
            margin-bottom: 5px;
        }

        .ph-help-subtitle {
            color: #a6bfdf;
            font-size: 12px;
            margin-bottom: 13px;
        }

        /* Company footer */
        .ph-footer {
            display: flex;
            align-items: center;
            gap: 10px;
            margin-top: 20px;
            padding: 13px 6px 5px 6px;
            border-top: 1px solid rgba(255,255,255,.08);
        }

        .ph-footer-logo {
            display: flex;
            align-items: center;
            justify-content: center;
            width: 35px;
            height: 35px;
            border-radius: 10px;
            background: #203654;
            color: #91b9ff;
            font-size: 12px;
            font-weight: 800;
        }

        .ph-footer-name {
            color: #ffffff;
            font-size: 11px;
            font-weight: 700;
        }

        .ph-footer-version {
            color: #7895ba;
            font-size: 10px;
            margin-top: 3px;
        }

        /* Hide Streamlit's default sidebar navigation headings */
        section[data-testid="stSidebar"] div[data-testid="stMarkdownContainer"] p {
            overflow-wrap: anywhere;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )

    # --------------------------------------------------
    # BRAND
    # --------------------------------------------------
    with st.sidebar:
        st.markdown(
            """
            <div class="ph-brand">
                <div class="ph-brand-icon">Ⅲ</div>
                <div>
                    <div class="ph-brand-name">PeopleHub</div>
                    <div class="ph-brand-tagline">WORK · GROW · BELONG</div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        st.markdown(
            '<div class="ph-section-label">Workspace</div>',
            unsafe_allow_html=True,
        )

        # --------------------------------------------------
        # NAVIGATION
        # --------------------------------------------------
        for page in pages:
            is_active = page == current_page

            if is_active:
                st.markdown(
                    """
                    <style>
                    section[data-testid="stSidebar"]
                    div.stButton:has(button[kind="primary"])
                    button {
                        background: #3267ed !important;
                        color: white !important;
                        border-radius: 12px !important;
                        font-weight: 700 !important;
                    }
                    </style>
                    """,
                    unsafe_allow_html=True,
                )

            if st.button(
                page,
                key=f"sidebar_{user_role}_{page}",
                use_container_width=True,
                type="primary" if is_active else "secondary",
            ):
                st.session_state.current_page = page
                st.rerun()

        # --------------------------------------------------
        # AI ASSISTANT CARD
        # --------------------------------------------------
        st.markdown(
            """
            <div class="ph-help-card">
                <div class="ph-help-icon">✦</div>
                <div class="ph-help-title">Need help?</div>
                <div class="ph-help-subtitle">
                    Ask our AI Assistant
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        if st.button(
            "✦  Chat Now  ›",
            key="sidebar_chat_now",
            use_container_width=True,
        ):
            st.session_state["open_chatbot"] = True
            st.rerun()

        # --------------------------------------------------
        # FOOTER
        # --------------------------------------------------
        st.markdown(
            """
            <div class="ph-footer">
                <div class="ph-footer-logo">PH</div>
                <div>
                    <div class="ph-footer-name">PeopleHub Inc.</div>
                    <div class="ph-footer-version">
                        Employee Portal v2.4
                    </div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        st.markdown("<div style='height:12px'></div>", unsafe_allow_html=True)

        if st.button(
            "↪  Sign Out",
            key="sidebar_sign_out",
            use_container_width=True,
        ):
            logout()

    return st.session_state.current_page