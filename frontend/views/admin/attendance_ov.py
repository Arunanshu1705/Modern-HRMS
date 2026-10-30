"""
HR / Admin > Attendance. Org-wide tiles, six-month attendance trend, today's attendance records
(edit a record to correct a timesheet flag), CSV export.
"""
from datetime import time

import streamlit as st

from utils import store
from utils.admin_layout import abtn, act, acts, admin_head, csv_text, open_dialog, run_dialogs, stat_tiles, toolbar
from utils.ui import card_title, esc, table

RATES = [88, 91, 92, 94, 93, 96]
STATUS_OPTS = ["All", "Active", "On Leave"]


def _spill(s: str) -> str:
    return f'<span class="u-pill {"p-purple" if s == "On Leave" else "p-ok"}">{esc(s)}</span>'


def _t(txt):
    if not txt:
        return None
    h, m = map(int, txt.split(":"))
    return time(h, m)


@st.dialog("Edit attendance record")
def edit_dialog(emp):
    a = next((x for x in store.attendance() if x["emp"] == emp), None)
    if not a:
        st.warning("Record not found.")
        return
    st.markdown(f"**{emp}**")
    with st.form(f"att_edit_{emp.replace(' ', '_')}", border=False):
        c1, c2 = st.columns(2)
        t_in = c1.time_input("Check in", value=_t(a["in"]) or time(9, 0))
        t_out = c2.time_input("Check out", value=_t(a["out"]) or time(18, 0))
        no_out = st.checkbox("Still working (no check-out yet)", value=a["out"] is None and a["in"] is not None)
        absent = st.checkbox("No check-in today", value=a["in"] is None)
        ok = st.form_submit_button("Save record", type="primary", use_container_width=True)
    if ok:
        if not absent and not no_out and t_out <= t_in:
            st.error("Check-out must be after check-in.")
            return
        store.update_attendance(emp, None if absent else t_in.strftime("%H:%M"), None if (absent or no_out) else t_out.strftime("%H:%M"))
        st.rerun()


@st.dialog("Filter attendance")
def filter_dialog(_=None):
    cur = st.session_state.get("att_f_status", "All")
    status = st.selectbox("Status", STATUS_OPTS, index=STATUS_OPTS.index(cur))
    c1, c2 = st.columns(2)
    if c1.button("Clear", key="attf_clear", use_container_width=True):
        st.session_state["att_f_status"] = "All"
        st.rerun()
    if c2.button("Apply", key="attf_apply", type="primary", use_container_width=True):
        st.session_state["att_f_status"] = status
        st.rerun()


def render_admin_attendance():
    s = st.session_state
    admin_head("Team Attendance", "Monitor daily attendance and working-hour trends.")
    q, right = toolbar("att", "Search attendance...")
    recs = store.attendance()
    if s.get("att_f_status", "All") != "All":
        recs = [a for a in recs if a["status"] == s["att_f_status"]]
    if q:
        recs = [a for a in recs if q in f'{a["emp"]} {a["status"]}'.lower()]
    with right:
        if st.button("Filter · 1" if s.get("att_f_status", "All") != "All" else "Filter", key="ubg_att_filter"):
            filter_dialog()
        st.download_button("Export Report", key="ubp_att_export", mime="text/csv", file_name="attendance-report.csv",
                           data=csv_text(["Employee", "Check In", "Check Out", "Hours", "Status"],
                                         [[a["emp"], store.clock12(a["in"]), store.clock12(a["out"]), store.hours_text(a), a["status"]] for a in recs]))

    t = store.totals()
    st.markdown(stat_tiles([("Present", t["present"], f'{t["pct_present"]} of workforce'), ("Late", t["late"], f'{t["pct_late"]} of workforce'),
                            ("On Leave", t["on_leave"], f'{t["pct_leave"]} of workforce'), ("Absent", t["absent"], f'{t["pct_absent"]} of workforce')]), unsafe_allow_html=True)

    labels, _ = store.headcount_series(6)
    cols = "".join(f'<div class="col"><div class="track"><i style="height:{r}%" title="{lb}: {r}%"></i></div><b>{r}%</b><span>{esc(lb)}</span></div>' for r, lb in zip(RATES, labels))
    with st.container(key="uc_aa_trend"):
        with st.container(horizontal=True, key="uchead_aatr", vertical_alignment="top"):
            st.markdown(card_title("Organization attendance trend", "Attendance rate for the last six months"), unsafe_allow_html=True)
            st.markdown('<div class="u"><span class="a-count" style="background:transparent">Target 95%</span></div>', unsafe_allow_html=True)
        st.markdown(f'<div class="u"><div class="a-rate-wrap"><div class="a-rate">{cols}</div></div></div>', unsafe_allow_html=True)

    with st.container(key="uc_aa_tbl"):
        with st.container(horizontal=True, key="uchead_aatbl", vertical_alignment="top"):
            st.markdown(card_title("Attendance", "Showing the latest PeopleHub records"), unsafe_allow_html=True)
            st.markdown(f'<div class="u"><span class="a-count">{len(recs)} record{"s" if len(recs) != 1 else ""}</span></div>', unsafe_allow_html=True)
        rows = [[f'<span class="a-name">{esc(a["emp"])}</span>', store.clock12(a["in"]), store.clock12(a["out"]), esc(store.hours_text(a)), _spill(a["status"]),
                 f'<span class="a-acts">{abtn("att_edit_" + a["emp"].replace(" ", "_"), "Edit")}</span>'] for a in recs]
        st.markdown(table(["Employee", "Check In", "Check Out", "Hours", "Status", "Actions"], rows), unsafe_allow_html=True)

    with acts():
        for a in store.attendance():
            act("att_edit_" + a["emp"].replace(" ", "_"), open_dialog, "edit", a["emp"])
    run_dialogs({"edit": edit_dialog})
