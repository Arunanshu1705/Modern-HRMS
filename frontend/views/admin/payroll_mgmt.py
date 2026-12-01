"""
HR / Admin > Payroll. Monthly runs, salary structures, mark paid, payslips, CSV export.
"""
from datetime import date

import streamlit as st

from services.api_client import ApiError, attempt, flash
from utils import store
from utils.admin_layout import abtn, act, acts, admin_head, csv_text, open_dialog, run_dialogs, toolbar
from utils.ui import card_title, esc, pill, table

STATUS_OPTS = ["All", "Paid", "Processing", "Failed"]
EARNINGS = [("basic_salary", "Basic salary"), ("hra", "HRA"), ("da", "DA"), ("transport_allowance", "Transport allowance"),
            ("medical_allowance", "Medical allowance"), ("other_allowances", "Other allowances")]
DEDUCTIONS = [("pf_deduction", "PF deduction"), ("tax_deduction", "Tax deduction"), ("other_deductions", "Other deductions")]


def _run(year: int, month: int) -> None:
    result = store.run_payroll(year, month)
    text = f'{result["created"]} payroll record(s) created.'
    if result["missing_salary"]:
        text += " No salary structure: " + ", ".join(result["missing_salary"]) + "."
    flash(text, "success" if result["created"] else "error")


@st.dialog("Process salary")
def process_dialog(_=None):
    opts = store.last_months(12)
    year, month = st.selectbox("Payroll month", opts, format_func=lambda o: store.month_label(*o))
    try:
        est = store.payroll_estimate(year, month)
    except ApiError as exc:
        st.error(str(exc))
        return
    st.markdown(f"""
| | |
|---|---|
| Employees included | **{est['headcount']}** |
| Gross salary | **{store.money(est['gross'])}** |
| Deductions | **{store.money(est['deductions'])}** |
| Net payable | **{store.money(est['net'])}** |
""".replace("$", "\\$"))
    st.caption("Employees already processed for this month are skipped. Employees need a salary structure.")
    if st.button("Process payroll", key="pay_process_ok", type="primary", use_container_width=True, disabled=not est["headcount"]):
        if attempt(_run, year, month):
            st.rerun()


@st.dialog("Salary structure", width="large")
def salary_dialog(_=None):
    people = {e["id"]: f'{e["name"]} ({e["code"]})' for e in store.employees()}
    eid = st.selectbox("Employee", list(people), format_func=people.get, key="sal_emp")
    if eid is None:
        return
    try:
        cur = store.salary_detail(eid)
        st.caption(f'Current structure effective from {cur["effective_date"]}. Saving adds a new one and keeps the history.')
    except ApiError as exc:
        if exc.status != 404:
            st.error(str(exc))
            return
        cur = {}
        st.caption("No salary structure yet.")
    with st.form(f"sal_form_{eid}", border=False):
        cols = st.columns(3)
        values = {}
        for i, (key, label) in enumerate(EARNINGS + DEDUCTIONS):
            values[key] = cols[i % 3].number_input(label, min_value=0.0, value=float(cur.get(key) or 0), step=100.0, key=f"sal_{eid}_{key}")
        effective = st.date_input("Effective from", value=date.today().replace(day=1), format="DD-MM-YYYY")
        ok = st.form_submit_button("Save structure", type="primary", use_container_width=True)
    if ok:
        if values["basic_salary"] <= 0:
            st.error("Enter the basic salary.")
        elif attempt(store.add_salary_detail, eid, {**values, "effective_date": effective.isoformat()}):
            flash("Salary structure saved.", "success")
            st.rerun()


@st.dialog("Payroll details", width="large")
def detail_dialog(ident):
    year, month = ident
    st.markdown(f"**{store.month_label(year, month)}**")
    rows = store.payroll_records(year, month)
    st.markdown(table(["Employee", "Present / Absent", "Gross", "Deductions", "Net", "Status"], [
        [esc(r["employee_name"]), f'{r["days_present"]} / {r["days_absent"]}', store.money(r["total_earnings"]), store.money(r["total_deductions"]),
         store.money(r["net_salary"]), pill(store.PAY_LABEL[r["status"]])] for r in rows]), unsafe_allow_html=True)
    by_id = {r["id"]: r for r in rows}
    pid = st.selectbox("Payslip", list(by_id), format_func=lambda i: by_id[i]["employee_name"], key="pay_slip_emp")
    if pid is not None:
        try:
            st.download_button("Download payslip (PDF)", data=store.payslip_pdf(pid), mime="application/pdf", on_click="ignore",
                               file_name=f'payslip-{by_id[pid]["employee_code"]}-{year}-{month:02d}.pdf', use_container_width=True)
        except ApiError as exc:
            st.error(str(exc))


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


def _run_csv(p: dict) -> str:
    rows = [[r["employee_code"], r["employee_name"], p["month"], r["total_earnings"], r["total_deductions"], r["net_salary"], store.PAY_LABEL[r["status"]]]
            for r in store.payroll_records(p["year"], p["month_no"])]
    return csv_text(["Code", "Employee", "Month", "Gross", "Deductions", "Net Salary", "Status"], rows)


def render_admin_payroll():
    s = st.session_state
    admin_head("Payroll", "Review payroll cycles, totals, and payment status.")
    q, right = toolbar("pay", "Search payroll...")
    with right:
        if st.button("Filter · 1" if s.get("pay_f_status", "All") != "All" else "Filter", key="ubg_pay_filter"):
            filter_dialog()
        if st.button("Salary Structure", key="ubg_pay_salary"):
            salary_dialog()
        if st.button("Process Salary", key="ubp_pay_process"):
            process_dialog()

    recs = runs = store.payroll_runs()
    if s.get("pay_f_status", "All") != "All":
        recs = [p for p in recs if p["status"] == s["pay_f_status"]]
    if q:
        recs = [p for p in recs if q in f'{p["month"]} {p["status"]}'.lower()]

    with st.container(key="uc_ap_tbl"):
        with st.container(horizontal=True, key="uchead_aptbl", vertical_alignment="top"):
            st.markdown(card_title("Payroll history", "Monthly salary runs and payslips"), unsafe_allow_html=True)
            st.markdown(f'<div class="u"><span class="a-count">{len(recs)} run{"s" if len(recs) != 1 else ""}</span></div>', unsafe_allow_html=True)
        rows = []
        for p in recs:
            i = p["id"]
            actions = ((abtn(f"pay_paid_{i}", "Mark paid", "ok") if p["status"] != "Paid" else "")
                       + abtn(f"pay_view_{i}", "Details") + abtn(f"dl_pay_{i}", "CSV"))
            rows.append([esc(p["month"]), str(p["headcount"]), store.money(p["gross"]), store.money(p["deductions"]), store.money(p["net"]), pill(p["status"]),
                         f'<span class="a-acts">{actions}</span>'])
        st.markdown(table(["Month", "Employees", "Gross", "Deductions", "Net Salary", "Status", "Actions"], rows), unsafe_allow_html=True)

    with acts():
        for p in runs:
            i = p["id"]
            if p["status"] != "Paid":
                act(f"pay_paid_{i}", store.mark_paid, p["year"], p["month_no"])
            act(f"pay_view_{i}", open_dialog, "view", (p["year"], p["month_no"]))
        for p in recs:
            st.download_button("·", data=_run_csv(p), file_name=f"payroll-{p['month'].replace(' ', '-').lower()}.csv", mime="text/csv",
                               key=f"act_dl_pay_{p['id']}", on_click="ignore")
    run_dialogs({"view": detail_dialog})
