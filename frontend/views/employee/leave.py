"""
Employee > Leave page.
Balance tiles, "Apply for Leave" dialog, filterable request table, cancel.
"""
from datetime import date

import streamlit as st

from services.api_client import attempt, guarded
from utils import me
from utils.store import fmt_days, fmt_range
from utils.ui import card_title, ensure_state, esc, inject_css, page_head, pill, stat_cards, table

TILES = {"annual": ("send", "purple"), "sick": ("calendar", "green"), "casual": ("clock", "blue"), "comp": ("award", "amber")}

EXTRA_CSS = """
<style>
[class*="st-key-leave_filter"] { width: 180px !important; flex: 0 0 auto !important; }
[class*="st-key-leave_filter"] div[data-baseweb="select"] > div { border: 1px solid #e3e8f0 !important; border-radius: 10px !important; background: #fff !important; min-height: 40px; font-size: .72rem; }
</style>
"""


@st.dialog("Apply for leave")
def apply_dialog():
    balances = {b["type"]: b for b in me.leave_balances()}
    if not balances:
        st.info("No leave types are set up yet. Please contact HR.")
        return
    with st.form("leave_form", border=False):
        leave_type = st.selectbox("Leave type", list(balances), format_func=lambda n: f'{n} ({balances[n]["remaining"] - balances[n]["pending"]} available)')
        c1, c2 = st.columns(2)
        start = c1.date_input("Start date", value=date.today())
        end = c2.date_input("End date", value=date.today())
        reason = st.text_input("Reason", placeholder="Add a short reason", max_chars=500)
        submitted = st.form_submit_button("Submit request", type="primary", use_container_width=True)
    if submitted:
        if end < start:
            st.error("End date cannot be before the start date.")
        elif not reason.strip():
            st.error("Please add a reason.")
        elif attempt(me.apply_leave, balances[leave_type]["type_id"], start, end, reason.strip()):
            st.rerun()


def _tile(b: dict):
    icon, tone = next((v for k, v in TILES.items() if b["type"].lower().startswith(k)), ("calendar", "teal"))
    note = f'of {b["total"]} days remaining' + (f' · {b["pending"]} pending' if b["pending"] else "")
    return b["type"], b["remaining"], note, icon, tone


def render_leave():
    ensure_state()
    inject_css(EXTRA_CSS)

    with page_head("Leave Management", "Plan time off and manage your leave requests."):
        if st.button("＋  Apply for Leave", key="ubp_leave_apply"):
            apply_dialog()

    st.markdown(stat_cards([_tile(b) for b in me.leave_balances()]), unsafe_allow_html=True)

    with st.container(key="uc_leave_tbl"):
        with st.container(horizontal=True, key="uchead_leavetbl", vertical_alignment="top"):
            st.markdown(card_title("My leave requests", "Review and track all your applications"), unsafe_allow_html=True)
            flt = st.selectbox("Filter", ["All requests", "Approved", "Pending", "Rejected", "Cancelled"],
                               label_visibility="collapsed", key="leave_filter")
        reqs = all_reqs = me.leave_requests()
        if flt != "All requests":
            reqs = [r for r in reqs if r["status"] == flt]
        rows = []
        for r in reqs:
            note = f'<br><span style="color:#8b96a8">HR: {esc(r["note"])}</span>' if r["note"] else ""
            rows.append([esc(r["type"]), esc(fmt_range(r)), fmt_days(r["days"]), esc(r["reason"]) + note, pill(r["status"])])
        st.markdown(table(["Leave Type", "Date Range", "Duration", "Reason", "Status"], rows), unsafe_allow_html=True)

    open_reqs = {r["id"]: r for r in all_reqs
                 if r["status"] == "Pending" or (r["status"] == "Approved" and r["start"] > date.today())}
    if open_reqs:
        with st.container(key="uc_leave_cancel"):
            st.markdown(card_title("Cancel a request", "Pending requests, or approved leave that has not started"), unsafe_allow_html=True)
            c1, c2 = st.columns([4, 1], vertical_alignment="bottom")
            rid = c1.selectbox("Request", list(open_reqs), label_visibility="collapsed", key="leave_cancel_id",
                               format_func=lambda i: f'{open_reqs[i]["type"]} · {fmt_range(open_reqs[i])} · {open_reqs[i]["status"]}' if i in open_reqs else "")
            c2.button("Cancel request", key="ubg_leave_cancel", on_click=guarded(me.cancel_leave), args=(rid,), use_container_width=True)
