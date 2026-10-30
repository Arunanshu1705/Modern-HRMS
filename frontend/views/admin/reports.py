"""
HR / Admin > Reports. Generated reports list, create a report, download as CSV (built from live data).
"""
import calendar
from datetime import date

import streamlit as st

from utils import store
from utils.admin_layout import act, acts, admin_head, csv_text, run_dialogs, toolbar
from utils.ui import card_title, esc

KINDS = ["Workforce", "Attendance", "Payroll", "Leave", "Projects"]


def report_csv(kind: str, period: str) -> str:
    if kind == "Workforce":
        return csv_text(["Employee", "Role", "Department", "Status", "Email", "Experience (yrs)"],
                        [[e["name"], e["role"], e["dept"], e["status"], e["email"], e["exp"]] for e in store.employees()])
    if kind == "Attendance":
        return csv_text(["Employee", "Check In", "Check Out", "Hours", "Status"],
                        [[a["emp"], store.clock12(a["in"]), store.clock12(a["out"]), store.hours_text(a), a["status"]] for a in store.attendance()])
    if kind == "Payroll":
        return csv_text(["Employee", "Month", "Gross", "Deductions", "Net Salary", "Status"],
                        [[p["emp"], p["month"], p["gross"], p["deductions"], p["net"], p["status"]] for p in store.payroll()])
    if kind == "Leave":
        return csv_text(["Employee", "Leave Type", "From", "To", "Days", "Status", "Reason"],
                        [[r["emp"], r["type"], r["start"], r["end"], r["days"], r["status"], r["reason"]] for r in store.leave_list()])
    return csv_text(["Project", "Status", "Progress %", "Deadline", "Team"],
                    [[p["name"], p["status"], p["progress"], p["deadline"], "; ".join(p["team"])] for p in store.projects()])


def _periods() -> list:
    t = date.today()
    out = []
    for k in range(0, -6, -1):
        idx = t.year * 12 + t.month - 1 + k
        y, m = divmod(idx, 12)
        out.append(f"{calendar.month_name[m + 1]} {y}")
    return out


@st.dialog("Create report")
def create_dialog(_=None):
    with st.form("rep_form", border=False):
        name = st.text_input("Report name", placeholder="e.g. Quarterly Headcount")
        kind = st.selectbox("Report type", KINDS)
        period = st.selectbox("Period", _periods())
        ok = st.form_submit_button("Generate report", type="primary", use_container_width=True)
    if ok:
        if not name.strip():
            st.error("Report name is required.")
            return
        store.add_report(name, kind, period)
        st.rerun()


@st.dialog("Filter reports")
def filter_dialog(_=None):
    opts = ["All"] + KINDS
    cur = st.session_state.get("rep_f_kind", "All")
    kind = st.selectbox("Report type", opts, index=opts.index(cur))
    c1, c2 = st.columns(2)
    if c1.button("Clear", key="repf_clear", use_container_width=True):
        st.session_state["rep_f_kind"] = "All"
        st.rerun()
    if c2.button("Apply", key="repf_apply", type="primary", use_container_width=True):
        st.session_state["rep_f_kind"] = kind
        st.rerun()


def render_admin_reports():
    s = st.session_state
    admin_head("Reports & Analytics", "Explore workforce insights and export HR reports.")
    q, right = toolbar("rep", "Search reports...")
    with right:
        if st.button("Filter · 1" if s.get("rep_f_kind", "All") != "All" else "Filter", key="ubg_rep_filter"):
            filter_dialog()
        if st.button("Create Report", key="ubp_rep_create"):
            create_dialog()

    recs = store.reports()
    if s.get("rep_f_kind", "All") != "All":
        recs = [r for r in recs if r["kind"] == s["rep_f_kind"]]
    if q:
        recs = [r for r in recs if q in f'{r["name"]} {r["kind"]} {r["period"]}'.lower()]

    with st.container(key="uc_ar_list"):
        with st.container(horizontal=True, key="uchead_arlist", vertical_alignment="top"):
            st.markdown(card_title("Generated reports", "Create, review, and download HR reports"), unsafe_allow_html=True)
            st.markdown(f'<div class="u"><span class="a-count">{len(recs)} report{"s" if len(recs) != 1 else ""}</span></div>', unsafe_allow_html=True)
        rows = "".join(
            f'<div class="a-row"><div class="a-rtile">R</div><div class="mid"><b class="t">{esc(r["name"])}</b><span class="s">{esc(r["kind"])} · {esc(r["period"])}</span></div>'
            f'<span class="gen">Generated {r["generated"]:%b} {r["generated"].day}, {r["generated"].year}</span>'
            f'<span class="u-pill p-ok">{esc(r["status"])}</span><span class="a-acts"><span class="a-btn pri aact aact-dl_rep_{r["id"]}">Download CSV</span></span></div>'
            for r in recs) or '<div class="u-empty">No reports found.</div>'
        st.markdown(f'<div class="u" style="margin-top:8px">{rows}</div>', unsafe_allow_html=True)

    with acts():
        for r in store.reports():
            st.download_button("·", data=report_csv(r["kind"], r["period"]), mime="text/csv", key=f"act_dl_rep_{r['id']}", on_click="ignore",
                               file_name=f"{r['name'].lower().replace(' ', '-')}.csv")
    run_dialogs({})
