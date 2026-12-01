"""
HR / Admin > Reports. Generated reports list, create a report, download as CSV (built from live data).
"""
import streamlit as st

from services.api_client import attempt
from utils import store
from utils.admin_layout import abtn, act, acts, admin_head, csv_text, open_dialog, run_dialogs, toolbar
from utils.ui import card_title, esc, table

KINDS = ["Workforce", "Attendance", "Payroll", "Leave", "Projects"]


def report_csv(rid: int) -> str:
    data = store.report_table(rid)
    return csv_text(data["headers"], data["rows"])


@st.dialog("Report preview", width="large")
def preview_dialog(rid):
    data = store.report_table(rid)
    st.markdown(f'**{esc(data["name"])}**')
    st.markdown(table(data["headers"], [[esc(str(v)) for v in row] for row in data["rows"]]), unsafe_allow_html=True)


@st.dialog("Create report")
def create_dialog(_=None):
    with st.form("rep_form", border=False):
        name = st.text_input("Report name", placeholder="e.g. Monthly Headcount", max_chars=200)
        kind = st.selectbox("Report type", KINDS)
        year, month = st.selectbox("Period", store.last_months(12), format_func=lambda o: store.month_label(*o))
        ok = st.form_submit_button("Generate report", type="primary", use_container_width=True)
    if ok:
        if not name.strip():
            st.error("Report name is required.")
        elif attempt(store.add_report, name, kind, year, month):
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

    recs = all_recs = store.reports()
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
            f'<span class="a-acts">{abtn(f"rep_view_{r['id']}", "Preview")}<span class="a-btn pri aact aact-dl_rep_{r["id"]}">Download CSV</span>{abtn(f"rep_del_{r['id']}", "Delete", "bad")}</span></div>'
            for r in recs) or '<div class="u-empty">No reports found.</div>'
        st.markdown(f'<div class="u" style="margin-top:8px">{rows}</div>', unsafe_allow_html=True)

    with acts():
        for r in all_recs:
            act(f"rep_view_{r['id']}", open_dialog, "view", r["id"])
            act(f"rep_del_{r['id']}", store.delete_report, r["id"])
        for r in recs:
            st.download_button("·", data=report_csv(r["id"]), mime="text/csv", key=f"act_dl_rep_{r['id']}", on_click="ignore",
                               file_name=f"{r['name'].lower().replace(' ', '-')}.csv")
    run_dialogs({"view": preview_dialog})
