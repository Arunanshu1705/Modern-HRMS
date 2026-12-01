"""
HR / Admin > Attendance. Org-wide tiles, six-month attendance trend, records of any day (edit to
correct them), missing check-outs, CSV export.
"""
from datetime import date, time

import streamlit as st

from services.api_client import attempt
from utils import store
from utils.admin_layout import abtn, act, acts, admin_head, csv_text, open_dialog, run_dialogs, stat_tiles, toolbar
from utils.ui import card_title, esc, pill, table

STATUS_OPTS = ["All", "Present", "Late", "Absent", "On Leave", "Not checked in"]
HEADERS = ["Employee", "Check In", "Check Out", "Hours", "Status"]


def _t(txt):
    if not txt:
        return None
    h, m = map(int, txt.split(":"))
    return time(h, m)


@st.dialog("Edit attendance record")
def edit_dialog(ident):
    eid, day_text = ident
    day = date.fromisoformat(day_text)
    a = next((x for x in store.attendance(day) if x["id"] == eid), None)
    if not a:
        st.warning("Record not found.")
        return
    st.markdown(f'**{a["emp"]}** · {day:%B} {day.day}, {day.year}')
    with st.form(f"att_edit_{eid}_{day_text}", border=False):
        c1, c2 = st.columns(2)
        t_in = c1.time_input("Check in", value=_t(a["in"]) or time(9, 0), step=60)
        t_out = c2.time_input("Check out", value=_t(a["out"]) or time(18, 0), step=60)
        no_out = st.checkbox("No check-out yet", value=a["out"] is None and a["in"] is not None and day == date.today())
        absent = st.checkbox("Absent (no check-in)", value=a["status"] == "Absent")
        ok = st.form_submit_button("Save record", type="primary", use_container_width=True)
    if ok:
        if not absent and not no_out and t_out <= t_in:
            st.error("Check-out must be after check-in.")
        elif attempt(store.update_attendance, eid, day, t_in, None if no_out else t_out, absent):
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


def _row(a: dict, show_date: bool = False) -> list:
    name = f'<span class="a-name">{esc(a["emp"])}</span>' + (f'<br><span style="color:#8b96a8">{a["date"]:%b} {a["date"].day}, {a["date"].year}</span>' if show_date else "")
    return [name, store.clock12(a["in"]), store.clock12(a["out"]), esc(a["hours"]), pill(a["status"]),
            f'<span class="a-acts">{abtn(_key(a), "Edit")}</span>']


def _key(a: dict) -> str:
    return f'att_{a["id"]}_{a["date"]:%Y%m%d}'


def render_admin_attendance():
    s = st.session_state
    admin_head("Team Attendance", "Monitor daily attendance and working-hour trends.")
    q, right = toolbar("att", "Search attendance...")
    with right:
        day = st.date_input("Day", value=date.today(), max_value=date.today(), label_visibility="collapsed", key="att_day", format="DD-MM-YYYY")
        if st.button("Filter · 1" if s.get("att_f_status", "All") != "All" else "Filter", key="ubg_att_filter"):
            filter_dialog()
    recs = all_recs = store.attendance(day)
    if s.get("att_f_status", "All") != "All":
        recs = [a for a in recs if a["status"] == s["att_f_status"]]
    if q:
        recs = [a for a in recs if q in f'{a["emp"]} {a["code"]} {a["status"]}'.lower()]
    with right:
        st.download_button("Export Report", key="ubp_att_export", mime="text/csv", file_name=f"attendance-{day}.csv",
                           data=csv_text(HEADERS, [[a["emp"], store.clock12(a["in"]), store.clock12(a["out"]), a["hours"], a["status"]] for a in recs]))

    t = store.totals()
    st.markdown(stat_tiles([("Present today", t["present"], f'{t["pct_present"]} of workforce'), ("Late today", t["late"], f'{t["pct_late"]} of workforce'),
                            ("On leave today", t["on_leave"], f'{t["pct_leave"]} of workforce'), ("Absent / not in yet", t["absent"], f'{t["pct_absent"]} of workforce')]), unsafe_allow_html=True)

    cols = ""
    for m in store.monthly_attendance():
        r = m["rate"]
        cols += (f'<div class="col"><div class="track"><i style="height:{r or 0}%" title="{m["label"]}: {r if r is not None else "no data"}"></i></div>'
                 f'<b>{f"{r:.0f}%" if r is not None else "—"}</b><span>{esc(m["label"])}</span></div>')
    with st.container(key="uc_aa_trend"):
        with st.container(horizontal=True, key="uchead_aatr", vertical_alignment="top"):
            st.markdown(card_title("Organization attendance trend", "Attendance rate for the last six months"), unsafe_allow_html=True)
            st.markdown('<div class="u"><span class="a-count" style="background:transparent">Target 95%</span></div>', unsafe_allow_html=True)
        st.markdown(f'<div class="u"><div class="a-rate-wrap"><div class="a-rate">{cols}</div></div></div>', unsafe_allow_html=True)

    flags = store.attendance_flags()
    if flags:
        with st.container(key="uc_aa_flags"):
            st.markdown(card_title("Missing check-outs", "Past records of the last 30 days that need a check-out time"), unsafe_allow_html=True)
            st.markdown(table([*HEADERS, "Actions"], [_row(a, True) for a in flags]), unsafe_allow_html=True)

    with st.container(key="uc_aa_tbl"):
        with st.container(horizontal=True, key="uchead_aatbl", vertical_alignment="top"):
            st.markdown(card_title("Attendance", f"Records for {day:%A, %B} {day.day}, {day.year}"), unsafe_allow_html=True)
            st.markdown(f'<div class="u"><span class="a-count">{len(recs)} record{"s" if len(recs) != 1 else ""}</span></div>', unsafe_allow_html=True)
        st.markdown(table([*HEADERS, "Actions"], [_row(a) for a in recs]), unsafe_allow_html=True)

    with acts():
        for a in {_key(a): a for a in [*all_recs, *flags]}.values():
            act(_key(a), open_dialog, "edit", (a["id"], a["date"].isoformat()))
    run_dialogs({"edit": edit_dialog})
