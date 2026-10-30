"""
HR / Admin > Employees. Directory with search, filter, add / edit / remove, availability chart.
"""
import streamlit as st

from utils import store
from utils.admin_layout import abtn, act, acts, admin_head, open_dialog, run_dialogs, stat_tiles, toolbar
from utils.ui import card_title, compact, esc, table

STATUSES = ["Active", "On Leave", "Inactive"]
DEPTS = ["Design", "Engineering", "People & Culture", "Sales", "Finance", "Operations"]


def spill(status: str) -> str:
    cls = {"Active": "p-ok", "On Leave": "p-purple", "Inactive": "p-bad"}.get(status, "p-info")
    return f'<span class="u-pill {cls}">{esc(status)}</span>'


def _split(text: str) -> list:
    return [x.strip() for x in (text or "").split(",") if x.strip()]


def _employee_form(prefix: str, e: dict | None):
    e = e or {}
    c1, c2 = st.columns(2)
    name = c1.text_input("Full name", value=e.get("name", ""), key=f"{prefix}_name", placeholder="e.g. Aisha Khan")
    email = c2.text_input("Work email", value=e.get("email", ""), key=f"{prefix}_email", placeholder="name@peoplehub.com")
    c3, c4 = st.columns(2)
    role = c3.text_input("Role / job title", value=e.get("role", ""), key=f"{prefix}_role", placeholder="e.g. Product Designer")
    cur = e.get("dept", "Design")
    opts = DEPTS if cur in DEPTS else DEPTS + [cur]
    dept = c4.selectbox("Department", opts, index=opts.index(cur), key=f"{prefix}_dept")
    c5, c6 = st.columns(2)
    status = c5.selectbox("Status", STATUSES, index=STATUSES.index(e.get("status", "Active")), key=f"{prefix}_status")
    exp = c6.number_input("Years of experience", min_value=0, max_value=50, value=int(e.get("exp", 1)), key=f"{prefix}_exp")
    skills = st.text_input("Skills (comma separated)", value=", ".join(e.get("skills", [])), key=f"{prefix}_skills", placeholder="React, Design Systems")
    tools = st.text_input("Tools & technologies (comma separated)", value=", ".join(e.get("tools", [])), key=f"{prefix}_tools", placeholder="Figma, TypeScript")
    return name, email, role, dept, status, exp, skills, tools


@st.dialog("Add employee", width="large")
def add_dialog(_=None):
    with st.form("emp_add_form", border=False):
        name, email, role, dept, status, exp, skills, tools = _employee_form("ea", None)
        ok = st.form_submit_button("Add employee", type="primary", use_container_width=True)
    if ok:
        if not name.strip() or not role.strip():
            st.error("Full name and role are required.")
            return
        store.add_employee(name, role, dept, status, email, exp, _split(skills), _split(tools))
        for k in [k for k in st.session_state if k.startswith("ea_")]:
            del st.session_state[k]
        st.rerun()


@st.dialog("Edit employee", width="large")
def edit_dialog(eid):
    e = store.get_employee(eid)
    if not e:
        st.warning("This employee no longer exists.")
        return
    with st.form(f"emp_edit_form_{eid}", border=False):
        name, email, role, dept, status, exp, skills, tools = _employee_form(f"ee{eid}", e)
        ok = st.form_submit_button("Save changes", type="primary", use_container_width=True)
    if ok:
        if not name.strip() or not role.strip():
            st.error("Full name and role are required.")
            return
        old = e["name"]
        store.update_employee(eid, name=name.strip(), email=email.strip(), role=role.strip(), dept=dept, status=status, exp=int(exp),
                              skills=_split(skills), tools=_split(tools))
        if name.strip() != old:  # keep project teams / attendance in sync with the new name
            for p in store.projects():
                p["team"] = [name.strip() if m == old else m for m in p["team"]]
            for a in store.attendance():
                if a["emp"] == old:
                    a["emp"] = name.strip()
        st.rerun()


@st.dialog("Remove employee")
def remove_dialog(eid):
    e = store.get_employee(eid)
    if not e:
        st.warning("This employee no longer exists.")
        return
    st.markdown(f"Remove **{e['name']}** ({e['role']}) from the directory? They will also be removed from project teams.")
    c1, c2 = st.columns(2)
    if c1.button("Cancel", key="emp_rm_cancel", use_container_width=True):
        st.rerun()
    if c2.button("Remove", key="emp_rm_ok", type="primary", use_container_width=True):
        store.remove_employee(eid)
        st.rerun()


@st.dialog("Filter employees")
def filter_dialog(_=None):
    s = st.session_state
    st_opts, dp_opts = ["All"] + STATUSES, ["All"] + store.BUCKETS
    status = st.selectbox("Status", st_opts, index=st_opts.index(s.get("emp_f_status", "All")), key="empf_status")
    dept = st.selectbox("Department", dp_opts, index=dp_opts.index(s.get("emp_f_dept", "All")), key="empf_dept")
    c1, c2 = st.columns(2)
    if c1.button("Clear filters", key="empf_clear", use_container_width=True):
        s["emp_f_status"] = s["emp_f_dept"] = "All"
        st.rerun()
    if c2.button("Apply", key="empf_apply", type="primary", use_container_width=True):
        s["emp_f_status"], s["emp_f_dept"] = status, dept
        st.rerun()


def _availability(labels, vals):
    t = store.totals()
    leave = [10, 12, 9, 13, 12, t["on_leave"]]
    absent = [9, 7, 8, 6, 7, t["absent"]]
    groups = ""
    for i in range(6):
        pres = vals[i] - leave[i] - absent[i]
        hs = [(pres, "#2563eb", "Present"), (leave[i], "#7c3aed", "On leave"), (absent[i], "#ef4444", "Absent")]
        bars = "".join(f'<i style="height:{(v ** 0.45) / (pres ** 0.45) * 100:.0f}%;background:{c}" title="{lab}: {v}"></i>' for v, c, lab in hs)
        groups += f'<div class="a-bg"><div class="rows">{bars}</div></div>'
    lbls = "".join(f"<span>{esc(lb)}</span>" for lb in labels)
    return f'<div class="u"><div class="a-bars">{groups}</div><div class="a-lbls">{lbls}</div></div>'


def render_admin_employees():
    s = st.session_state
    admin_head("Employees", "Manage your people directory, roles, and employee records.")
    q, right = toolbar("emp", "Search employees...")
    n_f = sum(1 for k in ("emp_f_status", "emp_f_dept") if s.get(k, "All") != "All")
    with right:
        if st.button(f"Filter · {n_f}" if n_f else "Filter", key="ubg_emp_filter"):
            filter_dialog()
        if st.button("＋ Add Employee", key="ubp_emp_add"):
            add_dialog()

    t = store.totals()
    st.markdown(stat_tiles([("Total Employees", t["total"], f'{t["new_quarter"]} new this quarter'), ("Present Today", t["present"], f'{t["pct_present"]} attendance'),
                            ("On Leave", t["on_leave"], f'{store.pending_leave()} requests pending'),
                            ("Average Tenure", store.get_store()["org"]["avg_tenure"], store.get_store()["org"]["tenure_note"])]), unsafe_allow_html=True)

    labels, vals = store.headcount_series(6)
    with st.container(key="uc_ae_avail"):
        with st.container(horizontal=True, key="uchead_aeav", vertical_alignment="top"):
            st.markdown(card_title("Employee availability overview", "Monthly attendance, leave, and absence totals"), unsafe_allow_html=True)
            st.markdown('<div class="u"><div class="a-leg"><span><i style="background:#2563eb"></i>Present</span><span><i style="background:#7c3aed"></i>On leave</span>'
                        '<span><i style="background:#ef4444"></i>Absent</span></div></div>', unsafe_allow_html=True)
        st.markdown(_availability(labels, vals), unsafe_allow_html=True)

    emps = store.employees()
    if s.get("emp_f_status", "All") != "All":
        emps = [e for e in emps if e["status"] == s["emp_f_status"]]
    if s.get("emp_f_dept", "All") != "All":
        emps = [e for e in emps if store.bucket(e["dept"]) == s["emp_f_dept"]]
    if q:
        emps = [e for e in emps if q in f'{e["name"]} {e["role"]} {e["dept"]} {e["email"]} {e["status"]}'.lower()]

    with st.container(key="uc_ae_dir"):
        with st.container(horizontal=True, key="uchead_aedir", vertical_alignment="top"):
            st.markdown(card_title("Employees", "PeopleHub employee directory"), unsafe_allow_html=True)
            st.markdown(f'<div class="u"><span class="a-count">{len(emps)} record{"s" if len(emps) != 1 else ""}</span></div>', unsafe_allow_html=True)
        rows = [[f'<span class="a-name">{esc(e["name"])}</span>', esc(e["role"]), esc(e["dept"]), spill(e["status"]),
                 f'<span class="a-acts">{abtn(f"emp_edit_{e["id"]}", "Edit")}{abtn(f"emp_rm_{e["id"]}", "Remove", "bad")}</span>'] for e in emps]
        st.markdown(table(["Employee", "Role", "Department", "Status", "Actions"], rows), unsafe_allow_html=True)

    with acts():
        for e in store.employees():
            act(f"emp_edit_{e['id']}", open_dialog, "edit", e["id"])
            act(f"emp_rm_{e['id']}", open_dialog, "rm", e["id"])
    run_dialogs({"edit": edit_dialog, "rm": remove_dialog})
