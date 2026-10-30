"""
HR / Admin > Payroll. Payroll history, process a salary run, mark paid, download payslip summary.
"""
import calendar
from datetime import date

import streamlit as st

from utils import store
from utils.admin_layout import abtn, act, acts, admin_head, csv_text, open_dialog, run_dialogs, toolbar
from utils.ui import card_title, esc, pill, table

STATUS_OPTS = ["All", "Paid", "Processing"]


def _month_options() -> list:
    base = date.today()
    out = []
    for k in range(-1, 5):
        idx = base.year * 12 + base.month - 1 + k
        y, m = divmod(idx, 12)
        out.append(f"{calendar.month_name[m + 1]} {y}")
    done = {p["month"] for p in store.payroll()}
    return [m for m in out if m not in done] or out


def _pay(pid: int) -> None:
    store.set_payroll_status(pid, "Paid")


def _row_csv(p: dict) -> str:
    return csv_text(["Employee", "Month", "Gross", "Deductions", "Net Salary", "Status"], [[p["emp"], p["month"], p["gross"], p["deductions"], p["net"], p["status"]]])


@st.dialog("Process salary")
def process_dialog(_=None):
    opts = _month_options()
    month = st.selectbox("Payroll month", opts)
    est = store.payroll_estimate()
    st.markdown(f"""
| | |
|---|---|
| Employees included | **{est['headcount']}** |
| Gross salary | **{store.money(est['gross'])}** |
| Deductions | **{store.money(est['deductions'])}** |
| Net payable | **{store.money(est['net'])}** |
""")
    if st.button("Process payroll", key="pay_process_ok", type="primary", use_container_width=True):
        store.add_payroll(month)
        st.rerun()


@st.dialog("Filter payroll")
def filter_dialog(_=None):
    cur = st.session_state.get("pay_f_status", "All")
    status = st.selectbox("Status", STATUS_OPTS, index=STATUS_OPTS.index(cur))
    c1, c2 = st.columns(2)
    if c1.button("Clear", key="payf_clear", use_container_width=True):
        st.session_state["pay_f_status"] = "All"
        st.rerun()
    if c2.button("Apply", key="payf_apply", type="primary", use_container_width=True):
        st.session_state["pay_f_status"] = status
        st.rerun()


def render_admin_payroll():
    s = st.session_state
    admin_head("Payroll", "Review payroll cycles, totals, and payment status.")
    q, right = toolbar("pay", "Search payroll...")
    with right:
        if st.button("Filter · 1" if s.get("pay_f_status", "All") != "All" else "Filter", key="ubg_pay_filter"):
            filter_dialog()
        if st.button("Process Salary", key="ubp_pay_process"):
            process_dialog()

    recs = store.payroll()
    if s.get("pay_f_status", "All") != "All":
        recs = [p for p in recs if p["status"] == s["pay_f_status"]]
    if q:
        recs = [p for p in recs if q in f'{p["emp"]} {p["month"]} {p["status"]}'.lower()]

    with st.container(key="uc_ap_tbl"):
        with st.container(horizontal=True, key="uchead_aptbl", vertical_alignment="top"):
            st.markdown(card_title("Payroll history", "Employee salary payments and payslips"), unsafe_allow_html=True)
            st.markdown(f'<div class="u"><span class="a-count">{len(recs)} payment{"s" if len(recs) != 1 else ""}</span></div>', unsafe_allow_html=True)
        rows = []
        for p in recs:
            i = p["id"]
            actions = (abtn(f"pay_paid_{i}", "Mark paid", "ok") if p["status"] == "Processing" else "") + abtn(f"dl_pay_{i}", "Download")
            rows.append([esc(p["emp"]), esc(p["month"]), store.money(p["gross"]), store.money(p["deductions"]), store.money(p["net"]), pill(p["status"]),
                         f'<span class="a-acts">{actions}</span>'])
        st.markdown(table(["Employee", "Month", "Gross", "Deductions", "Net Salary", "Status", "Actions"], rows), unsafe_allow_html=True)

    with acts():
        for p in store.payroll():
            act(f"pay_paid_{p['id']}", _pay, p["id"])
            st.download_button("·", data=_row_csv(p), file_name=f"payroll-{p['month'].replace(' ', '-').lower()}.csv", mime="text/csv",
                               key=f"act_dl_pay_{p['id']}", on_click="ignore")
    run_dialogs({})
