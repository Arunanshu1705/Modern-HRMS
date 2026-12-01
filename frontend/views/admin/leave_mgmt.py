"""
HR / Admin > Leave Requests. Review, approve / reject, search, filter, leave policy.
Requests submitted from the Employee portal land here.
"""
import streamlit as st

from services.api_client import attempt
from utils import store
from utils.admin_layout import abtn, act, acts, admin_head, open_dialog, run_dialogs, toolbar
from utils.ui import card_title, esc, pill, table

STATUS_OPTS = ["All", "Pending", "Approved", "Rejected", "Cancelled"]


@st.dialog("Reject leave request")
def reject_dialog(rid):
    r = next((x for x in store.leave_list() if x["id"] == rid), None)
    if not r:
        st.warning("This request no longer exists.")
        return
    st.markdown(f'**{r["emp"]}** · {r["type"]} · {store.fmt_range(r)}')
    with st.form(f"lv_reject_{rid}", border=False):
        reason = st.text_input("Reason (the employee sees this)", max_chars=500)
        ok = st.form_submit_button("Reject request", type="primary", use_container_width=True)
    if ok and attempt(store.reject_leave, rid, reason.strip()):
        st.rerun()


@st.dialog("Filter leave requests")
def filter_dialog(_=None):
    s = st.session_state
    types = ["All"] + [t["name"] for t in store.leave_types()]
    status = st.selectbox("Status", STATUS_OPTS, index=STATUS_OPTS.index(s.get("lv_f_status", "All")))
    kind = st.selectbox("Leave type", types, index=types.index(s["lv_f_type"]) if s.get("lv_f_type") in types else 0)
    c1, c2 = st.columns(2)
    if c1.button("Clear", key="lvf_clear", use_container_width=True):
        s["lv_f_status"] = s["lv_f_type"] = "All"
        st.rerun()
    if c2.button("Apply", key="lvf_apply", type="primary", use_container_width=True):
        s["lv_f_status"], s["lv_f_type"] = status, kind
        st.rerun()


@st.dialog("Leave policy")
def policy_dialog(_=None):
    st.caption("Annual entitlement (days per employee). This year's balances are updated too.")
    types = store.leave_types()
    with st.form("lv_policy_form", border=False):
        vals = {t["id"]: st.number_input(t["name"], min_value=0, max_value=365, value=t["days_allowed"], key=f"pol_{t['id']}") for t in types}
        ok = st.form_submit_button("Save policy", type="primary", use_container_width=True)
    if ok:
        changed = [(t["id"], vals[t["id"]]) for t in types if vals[t["id"]] != t["days_allowed"]]
        if all(attempt(store.set_leave_days, ident, int(days)) for ident, days in changed):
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

    recs = all_recs = store.leave_list()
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
            elif r["status"] in ("Approved", "Rejected"):
                actions = abtn(f"lv_re_{i}", "Reopen")
            else:
                actions = ""
            rows.append([f'<span class="a-name">{esc(r["emp"])}</span><br><span style="color:#8b96a8">{esc(r["reason"])}</span>', esc(r["type"]), esc(store.fmt_range(r)),
                         store.fmt_days(r["days"]), pill(r["status"]), f'<span class="a-acts">{actions}</span>'])
        st.markdown(table(["Employee", "Leave Type", "Date", "Duration", "Status", "Actions"], rows), unsafe_allow_html=True)

    with acts():
        for r in all_recs:
            i = r["id"]
            if r["status"] == "Pending":
                act(f"lv_ok_{i}", store.approve_leave, i)
                act(f"lv_no_{i}", open_dialog, "reject", i)
            elif r["status"] in ("Approved", "Rejected"):
                act(f"lv_re_{i}", store.reopen_leave, i)
    run_dialogs({"reject": reject_dialog})
