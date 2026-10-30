"""
HR / Admin > Leave Requests. Review, approve / reject, search, filter, leave policy.
Requests submitted from the Employee portal land here through utils.store.
"""
import streamlit as st

from utils import store
from utils.admin_layout import abtn, act, acts, admin_head, open_dialog, run_dialogs, toolbar
from utils.ui import card_title, esc, pill, table

STATUS_OPTS = ["All", "Pending", "Approved", "Rejected"]


def _decide(rid: int, status: str) -> None:
    store.set_leave_status(rid, status)


@st.dialog("Filter leave requests")
def filter_dialog(_=None):
    s = st.session_state
    types = ["All"] + store.LEAVE_TYPES
    status = st.selectbox("Status", STATUS_OPTS, index=STATUS_OPTS.index(s.get("lv_f_status", "All")))
    kind = st.selectbox("Leave type", types, index=types.index(s.get("lv_f_type", "All")))
    c1, c2 = st.columns(2)
    if c1.button("Clear", key="lvf_clear", use_container_width=True):
        s["lv_f_status"] = s["lv_f_type"] = "All"
        st.rerun()
    if c2.button("Apply", key="lvf_apply", type="primary", use_container_width=True):
        s["lv_f_status"], s["lv_f_type"] = status, kind
        st.rerun()


@st.dialog("Leave policy")
def policy_dialog(_=None):
    st.caption("Annual entitlement (days per employee) for each leave type.")
    pol = store.policy()
    with st.form("lv_policy_form", border=False):
        vals = {k: st.number_input(k, min_value=0, max_value=365, value=int(v), key=f"pol_{k}") for k, v in pol.items()}
        ok = st.form_submit_button("Save policy", type="primary", use_container_width=True)
    if ok:
        pol.update({k: int(v) for k, v in vals.items()})
        st.rerun()


def render_admin_leave():
    s = st.session_state
    admin_head("Leave Requests", "Review and manage employee time-off requests.")
    q, right = toolbar("lv", "Search leave requests...")
    n_f = sum(1 for k in ("lv_f_status", "lv_f_type") if s.get(k, "All") != "All")
    with right:
        if st.button(f"Filter · {n_f}" if n_f else "Filter", key="ubg_lv_filter"):
            filter_dialog()
        if st.button("Leave Policy", key="ubp_lv_policy"):
            policy_dialog()

    recs = store.leave_list()
    if s.get("lv_f_status", "All") != "All":
        recs = [r for r in recs if r["status"] == s["lv_f_status"]]
    if s.get("lv_f_type", "All") != "All":
        recs = [r for r in recs if r["type"] == s["lv_f_type"]]
    if q:
        recs = [r for r in recs if q in f'{r["emp"]} {r["type"]} {r["status"]} {r["reason"]}'.lower()]

    with st.container(key="uc_al_tbl"):
        with st.container(horizontal=True, key="uchead_altbl", vertical_alignment="top"):
            st.markdown(card_title("Leave requests", "Review current employee applications"), unsafe_allow_html=True)
            st.markdown(f'<div class="u"><span class="a-count">{len(recs)} request{"s" if len(recs) != 1 else ""}</span></div>', unsafe_allow_html=True)
        rows = []
        for r in recs:
            i = r["id"]
            if r["status"] == "Pending":
                actions = abtn(f"lv_ok_{i}", "Approve", "ok") + abtn(f"lv_no_{i}", "Reject", "bad")
            else:
                actions = abtn(f"lv_re_{i}", "Reopen")
            rows.append([f'<span class="a-name" title="{esc(r["reason"])}">{esc(r["emp"])}</span>', esc(r["type"]), esc(store.fmt_range(r)),
                         store.fmt_days(r["days"]), pill(r["status"]), f'<span class="a-acts">{actions}</span>'])
        st.markdown(table(["Employee", "Leave Type", "Date", "Duration", "Status", "Actions"], rows), unsafe_allow_html=True)

    with acts():
        for r in store.leave_list():
            i = r["id"]
            act(f"lv_ok_{i}", _decide, i, "Approved")
            act(f"lv_no_{i}", _decide, i, "Rejected")
            act(f"lv_re_{i}", _decide, i, "Pending")
    run_dialogs({})
