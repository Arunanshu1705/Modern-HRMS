"""
Employee > Leave page.
Balance tiles, "Apply for Leave" dialog, filterable leave-request table.
Requests live in st.session_state.leave_requests (shared with the dashboard).
"""
from datetime import date

import streamlit as st

from utils.ui import compact, card_title, ensure_state, esc, inject_css, page_head, pill, stat_cards, table

LEAVE_TYPES = ["Annual Leave", "Sick Leave", "Casual Leave", "Comp-Off", "Work from Home"]
BALANCES = [  # (label, remaining, note, icon, tone)  - demo data
    ("Annual Leave", "12", "of 24 days remaining", "send", "purple"),
    ("Sick Leave", "7", "of 10 days remaining", "calendar", "green"),
    ("Casual Leave", "4", "of 6 days remaining", "clock", "blue"),
    ("Comp-Off", "2", "Valid until June", "award", "amber"),
]

EXTRA_CSS = """
<style>
[class*="st-key-leave_filter"] { width: 180px !important; flex: 0 0 auto !important; }
[class*="st-key-leave_filter"] div[data-baseweb="select"] > div { border: 1px solid #e3e8f0 !important; border-radius: 10px !important; background: #fff !important; min-height: 40px; font-size: .72rem; }
</style>
"""


@st.dialog("Apply for leave")
def apply_dialog():
    with st.form("leave_form", clear_on_submit=True, border=False):
        leave_type = st.selectbox("Leave type", LEAVE_TYPES)
        c1, c2 = st.columns(2)
        start = c1.date_input("Start date", value=date.today())
        end = c2.date_input("End date", value=date.today())
        reason = st.text_input("Reason", placeholder="Add a short reason")
        submitted = st.form_submit_button("Submit request", type="primary", use_container_width=True)
    if submitted:
        if end < start:
            st.error("End date cannot be before the start date.")
            return
        days = (end - start).days + 1
        rng = f"{start:%b} {start.day}" if start == end else f"{start:%b} {start.day} – {end:%b} {end.day}"
        st.session_state.leave_requests.insert(0, {
            "Leave Type": leave_type, "Date Range": rng,
            "Duration": f"{days} day{'s' if days != 1 else ''}",
            "Reason": reason.strip() or "Not provided", "Status": "Pending",
        })
        st.rerun()


def render_leave():
    ensure_state()
    inject_css(EXTRA_CSS)

    with page_head("Leave Management", "Plan time off and manage your leave requests."):
        if st.button("＋  Apply for Leave", key="ubp_leave_apply"):
            apply_dialog()

    st.markdown(stat_cards(BALANCES), unsafe_allow_html=True)

    with st.container(key="uc_leave_tbl"):
        with st.container(horizontal=True, key="uchead_leavetbl", vertical_alignment="top"):
            st.markdown(card_title("My leave requests", "Review and track all your applications"), unsafe_allow_html=True)
            flt = st.selectbox("Filter", ["All requests", "Approved", "Pending", "Rejected"],
                               label_visibility="collapsed", key="leave_filter")
        reqs = st.session_state.leave_requests
        if flt != "All requests":
            reqs = [r for r in reqs if r["Status"] == flt]
        st.markdown(table(
            ["Leave Type", "Date Range", "Duration", "Reason", "Status"],
            [[esc(r["Leave Type"]), esc(r["Date Range"]), esc(r["Duration"]), esc(r["Reason"]), pill(r["Status"])] for r in reqs],
        ), unsafe_allow_html=True)


render_employee_leave = render_leave
