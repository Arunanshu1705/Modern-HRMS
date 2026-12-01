"""
HR / Admin > Employees. Directory with search, filter, add / edit / remove, sign-in accounts,
departments, availability chart.
"""
from datetime import date

import streamlit as st

from services.api_client import attempt, flash
from utils import store
from utils.admin_layout import abtn, act, acts, admin_head, open_dialog, run_dialogs, stat_tiles, toolbar
from utils.ui import card_title, esc, table

STATUSES = ["Active", "On Leave", "Inactive"]


def spill(status: str) -> str:
    cls = {"Active": "p-ok", "On Leave": "p-purple", "Inactive": "p-bad"}.get(status, "p-info")
    return f'<span class="u-pill {cls}">{esc(status)}</span>'


def _split(text: str) -> list:
    return [x.strip() for x in (text or "").split(",") if x.strip()]


def _employee_form(prefix: str, e: dict | None):
    """(api fields, skills, tools) from the shared add / edit form."""
    e = e or {}
    depts = {d["name"]: d["id"] for d in store.departments()}
    names = list(depts)
    c1, c2, c3 = st.columns(3)
    first = c1.text_input("First name", value=e.get("first", ""), key=f"{prefix}_first", max_chars=100)
    last = c2.text_input("Last name", value=e.get("last", ""), key=f"{prefix}_last", max_chars=100)
    code = c3.text_input("Employee ID", value=e.get("code") or store.next_code(), key=f"{prefix}_code", max_chars=50, disabled=bool(e))
    c1, c2 = st.columns(2)
    email = c1.text_input("Work email", value=e.get("email", ""), key=f"{prefix}_email", placeholder="name@company.com")
    phone = c2.text_input("Phone", value=e.get("phone", ""), key=f"{prefix}_phone", max_chars=20)
    c1, c2 = st.columns(2)
    role = c1.text_input("Role / job title", value=e.get("designation", ""), key=f"{prefix}_role", placeholder="e.g. Product Designer", max_chars=100)
    dept = c2.selectbox("Department", names, index=names.index(e["dept"]) if e.get("dept") in names else None, key=f"{prefix}_dept", placeholder="Choose a department")
    c1, c2, c3 = st.columns(3)
    status = c1.selectbox("Status", STATUSES, index=STATUSES.index(e.get("status", "Active")), key=f"{prefix}_status")
    joined = c2.date_input("Joining date", value=e.get("join_date") or date.today(), min_value=date(1970, 1, 1), key=f"{prefix}_join", format="DD-MM-YYYY")
    prior = c3.number_input("Experience before joining (yrs)", min_value=0.0, max_value=60.0, step=0.5, value=float(e.get("prior", 0)), key=f"{prefix}_prior")
    skills = st.text_input("Skills (comma separated)", value=", ".join(e.get("skills", [])), key=f"{prefix}_skills", placeholder="React, Design Systems")
    tools = st.text_input("Tools & technologies (comma separated)", value=", ".join(e.get("tools", [])), key=f"{prefix}_tools", placeholder="Figma, TypeScript")
    fields = {"first_name": first.strip(), "last_name": last.strip(), "email": email.strip(), "phone": phone.strip() or None,
              "designation": role.strip(), "department_id": depts.get(dept), "status": status, "join_date": joined, "prior_experience_years": prior}
    if not e:
        fields["employee_code"] = code.strip()
    return fields, _split(skills), _split(tools)


def _missing(fields: dict) -> str:
    need = {"first_name": "first name", "last_name": "last name", "email": "email", "designation": "role"}
    gaps = [label for key, label in need.items() if not fields[key]]
    if fields.get("employee_code") == "":
        gaps.append("employee ID")
    return f"Please fill in: {', '.join(gaps)}." if gaps else ""


@st.dialog("Add employee", width="large")
def add_dialog(_=None):
    with st.form("emp_add_form", border=False):
        fields, skills, tools = _employee_form("ea", None)
        ok = st.form_submit_button("Add employee", type="primary", use_container_width=True)
    if ok:
        problem = _missing(fields)
        if problem:
            st.error(problem)
        elif attempt(store.save_employee, None, fields, skills, tools):
            for k in [k for k in st.session_state if k.startswith("ea_")]:
                del st.session_state[k]
            flash("Employee added. Create a sign-in under Account, or let them register.", "success")
            st.rerun()


@st.dialog("Edit employee", width="large")
def edit_dialog(eid):
    e = store.get_employee(eid)
    if not e:
        st.warning("This employee no longer exists.")
        return
    with st.form(f"emp_edit_form_{eid}", border=False):
        fields, skills, tools = _employee_form(f"ee{eid}", e)
        ok = st.form_submit_button("Save changes", type="primary", use_container_width=True)
    if ok:
        problem = _missing(fields)
        if problem:
            st.error(problem)
        elif attempt(store.save_employee, eid, fields, skills, tools):
            for k in [k for k in st.session_state if k.startswith(f"ee{eid}_")]:
                del st.session_state[k]
            st.rerun()


@st.dialog("Sign-in account")
def account_dialog(eid):
    e = store.get_employee(eid)
    if not e:
        st.warning("This employee no longer exists.")
        return
    st.markdown(f'**{e["name"]}** ({e["code"]})')
    if e["login_user_id"] is None:
        st.caption("No sign-in yet. Create one here, or the employee can register with their employee ID and work email.")
        with st.form(f"acc_new_{eid}", border=False):
            user_id = st.text_input("User ID", value=f'{e["first"]}.{e["last"]}'.lower().replace(" ", ""))
            password = st.text_input("Initial password", type="password", help="At least 8 characters with a letter and a number")
            admin = st.checkbox("HR / Admin access")
            ok = st.form_submit_button("Create sign-in", type="primary", use_container_width=True)
        if ok and attempt(store.create_login, eid, user_id, password, admin):
            flash("Sign-in created.", "success")
            st.rerun()
        return
    st.markdown(f'User ID: `{e["login_id"]}` · {"Active" if e["login_active"] else "Blocked or awaiting approval"}')
    label = "Block sign-in" if e["login_active"] else "Approve sign-in"
    if st.button(label, key=f"acc_toggle_{eid}", use_container_width=True, type="secondary" if e["login_active"] else "primary"):
        if attempt(store.set_login_active, e["login_user_id"], not e["login_active"]):
            st.rerun()
    with st.form(f"acc_pwd_{eid}", border=False):
        password = st.text_input("New password", type="password", help="At least 8 characters with a letter and a number")
        ok = st.form_submit_button("Reset password", use_container_width=True)
    if ok and attempt(store.reset_password, e["login_user_id"], password):
        flash("Password reset.", "success")
        st.rerun()


@st.dialog("Departments")
def department_dialog(_=None):
    st.markdown(table(["Department", "Code"], [[esc(d["name"]), esc(d["code"])] for d in store.departments()]), unsafe_allow_html=True)
    with st.form("dept_form", border=False):
        c1, c2 = st.columns([2, 1])
        name = c1.text_input("New department", max_chars=100)
        code = c2.text_input("Code", max_chars=50)
        ok = st.form_submit_button("Add department", type="primary", use_container_width=True)
    if ok:
        if not name.strip() or not code.strip():
            st.error("Name and code are required.")
        elif attempt(store.add_department, name, code):
            st.rerun()


@st.dialog("Remove employee")
def remove_dialog(eid):
    e = store.get_employee(eid)
    if not e:
        st.warning("This employee no longer exists.")
        return
    st.markdown(f"Remove **{e['name']}** ({e['role']}) from the directory? Their sign-in is blocked. Their attendance, leave and payroll history is kept.")
    c1, c2 = st.columns(2)
    if c1.button("Cancel", key="emp_rm_cancel", use_container_width=True):
        st.rerun()
    if c2.button("Remove", key="emp_rm_ok", type="primary", use_container_width=True):
        if attempt(store.remove_employee, eid):
            st.rerun()


@st.dialog("Filter employees")
def filter_dialog(_=None):
    s = st.session_state
    st_opts, dp_opts = ["All"] + STATUSES, ["All"] + [d["name"] for d in store.departments()] + ["Unassigned"]
    status = st.selectbox("Status", st_opts, index=st_opts.index(s.get("emp_f_status", "All")), key="empf_status")
    dept = st.selectbox("Department", dp_opts, index=dp_opts.index(s["emp_f_dept"]) if s.get("emp_f_dept") in dp_opts else 0, key="empf_dept")
    c1, c2 = st.columns(2)
    if c1.button("Clear filters", key="empf_clear", use_container_width=True):
        s["emp_f_status"] = s["emp_f_dept"] = "All"
        st.rerun()
    if c2.button("Apply", key="empf_apply", type="primary", use_container_width=True):
        s["emp_f_status"], s["emp_f_dept"] = status, dept
        st.rerun()


def _account_btn(e: dict) -> str:
    if e["login_user_id"] is not None and not e["login_active"] and e["status"] != "Inactive":
        return abtn(f"emp_acc_{e['id']}", "Approve account", "ok")
    return abtn(f"emp_acc_{e['id']}", "Account")


def _availability() -> str:
    rows = store.monthly_attendance()
    groups = ""
    for m in rows:
        top = max(m["present"], m["on_leave"], m["absent"], 1)
        hs = [(m["present"], "#2563eb", "Present"), (m["on_leave"], "#7c3aed", "On leave"), (m["absent"], "#ef4444", "Absent")]
        bars = "".join(f'<i style="height:{v / top * 100:.0f}%;background:{c}" title="{lab}: {v}"></i>' for v, c, lab in hs)
        groups += f'<div class="a-bg"><div class="rows">{bars}</div></div>'
    lbls = "".join(f'<span>{esc(m["label"])}</span>' for m in rows)
    return f'<div class="u"><div class="a-bars">{groups}</div><div class="a-lbls">{lbls}</div></div>'


def render_admin_employees():
    s = st.session_state
    admin_head("Employees", "Manage your people directory, roles, and employee records.")
    q, right = toolbar("emp", "Search employees...")
    n_f = sum(1 for k in ("emp_f_status", "emp_f_dept") if s.get(k, "All") != "All")
    with right:
        if st.button(f"Filter · {n_f}" if n_f else "Filter", key="ubg_emp_filter"):
            filter_dialog()
        if st.button("Departments", key="ubg_emp_dept"):
            department_dialog()
        if st.button("＋ Add Employee", key="ubp_emp_add"):
            add_dialog()

    t = store.totals()
    st.markdown(stat_tiles([("Total Employees", t["total"], f'{t["new_quarter"]} new this quarter'), ("Present Today", t["present"], f'{t["pct_present"]} attendance'),
                            ("On Leave", t["on_leave"], f'{store.pending_leave()} requests pending'),
                            ("Average Tenure", t["tenure"], "Active employees")]), unsafe_allow_html=True)

    with st.container(key="uc_ae_avail"):
        with st.container(horizontal=True, key="uchead_aeav", vertical_alignment="top"):
            st.markdown(card_title("Employee availability overview", "Average people per working day, by month"), unsafe_allow_html=True)
            st.markdown('<div class="u"><div class="a-leg"><span><i style="background:#2563eb"></i>Present</span><span><i style="background:#7c3aed"></i>On leave</span>'
                        '<span><i style="background:#ef4444"></i>Absent</span></div></div>', unsafe_allow_html=True)
        st.markdown(_availability(), unsafe_allow_html=True)

    emps = all_emps = store.employees()
    if s.get("emp_f_status", "All") != "All":
        emps = [e for e in emps if e["status"] == s["emp_f_status"]]
    if s.get("emp_f_dept", "All") != "All":
        emps = [e for e in emps if e["dept"] == s["emp_f_dept"]]
    if q:
        emps = [e for e in emps if q in f'{e["name"]} {e["code"]} {e["role"]} {e["dept"]} {e["email"]} {e["status"]}'.lower()]

    with st.container(key="uc_ae_dir"):
        with st.container(horizontal=True, key="uchead_aedir", vertical_alignment="top"):
            st.markdown(card_title("Employees", "PeopleHub employee directory"), unsafe_allow_html=True)
            st.markdown(f'<div class="u"><span class="a-count">{len(emps)} record{"s" if len(emps) != 1 else ""}</span></div>', unsafe_allow_html=True)
        rows = [[f'<span class="a-name">{esc(e["name"])}</span><br><span style="color:#8b96a8">{esc(e["code"])}</span>', esc(e["role"]), esc(e["dept"]), spill(e["status"]),
                 f'<span class="a-acts">{abtn(f"emp_edit_{e["id"]}", "Edit")}{_account_btn(e)}{abtn(f"emp_rm_{e["id"]}", "Remove", "bad")}</span>'] for e in emps]
        st.markdown(table(["Employee", "Role", "Department", "Status", "Actions"], rows), unsafe_allow_html=True)

    with acts():
        for e in all_emps:
            act(f"emp_edit_{e['id']}", open_dialog, "edit", e["id"])
            act(f"emp_acc_{e['id']}", open_dialog, "acc", e["id"])
            act(f"emp_rm_{e['id']}", open_dialog, "rm", e["id"])
    run_dialogs({"edit": edit_dialog, "acc": account_dialog, "rm": remove_dialog})
