"""
Employee > Payroll & Payslips page.
Net-salary banner, PDF payslips, yearly statement, salary structure, payroll history by year.
"""
import streamlit as st

from services.api_client import ApiError
from utils import me
from utils.admin_layout import csv_text
from utils.store import money
from utils.ui import card_title, compact, ensure_state, esc, inject_css, page_head, pill, table

STRUCTURE = [("Basic Salary", "basic_salary"), ("HRA", "hra"), ("DA", "da"), ("Transport Allowance", "transport_allowance"),
             ("Medical Allowance", "medical_allowance"), ("Other Allowances", "other_allowances"), ("PF Deduction", "pf_deduction"),
             ("Tax Deduction", "tax_deduction"), ("Other Deductions", "other_deductions")]

EXTRA_CSS = """
<style>
.st-key-pay_banner { background: linear-gradient(120deg, #0f2a52 0%, #173c74 55%, #1c4685 100%); border-radius: 18px; padding: 32px 32px; min-height: 172px;
  align-items: center !important; justify-content: space-between !important; width: 100% !important; box-shadow: 0 12px 28px rgba(15,42,82,.22); }
.st-key-pay_banner [data-testid="stMarkdownContainer"], .st-key-pay_banner p { color: #fff; }
.pay-l small { display: block; font-size: .6rem; font-weight: 800; letter-spacing: .12em; color: #9fb8de; }
.pay-l b { display: block; font-size: 2.5rem; font-weight: 600; letter-spacing: -.03em; margin: 14px 0 12px 0; color: #fff; line-height: 1; }
.pay-l span { font-size: .66rem; color: #b6c8e4; }
.pay-r { display: flex; align-items: center; gap: 34px; }
.pay-r > div { border-left: 1px solid rgba(255,255,255,.18); padding-left: 34px; }
.pay-r small { display: block; font-size: .64rem; font-weight: 700; color: #b6c8e4; }
.pay-r b { display: block; font-size: 1.05rem; font-weight: 800; color: #fff; margin-top: 10px; }
.st-key-ubp_pay_view button, .st-key-ubp_pay_view a { min-height: 48px; }
[class*="st-key-pay_year"] { width: 130px !important; flex: 0 0 auto !important; }
[class*="st-key-pay_year"] div[data-baseweb="select"] > div { border: 1px solid #e3e8f0 !important; border-radius: 10px !important; background: #fff !important; min-height: 40px; font-size: .72rem; }
</style>
"""


def _pdf(payroll_id: int) -> bytes:
    """Payslip bytes, kept for the session so a rerun does not render the PDF again."""
    cache = st.session_state.setdefault("_payslips", {})
    if payroll_id not in cache:
        cache[payroll_id] = me.payslip_pdf(payroll_id)
    return cache[payroll_id]


def render_payroll():
    ensure_state()
    inject_css(EXTRA_CSS)
    records = me.payroll()
    paid = [p for p in records if p["status"] == "Paid"]
    years = sorted({p["year"] for p in records}, reverse=True)

    with page_head("Payroll & Payslips", "View salary details and download your payslips."):
        if paid:
            y = paid[0]["year"]
            rows = [[p["month"], p["gross"], p["tax"], p["deductions"], p["net"]] for p in paid if p["year"] == y]
            totals = ["Total"] + [round(sum(r[i] for r in rows), 2) for i in range(1, 5)]
            st.download_button("↓  Tax Statement", key="ubg_pay_tax", mime="text/csv", file_name=f"tax-statement-{y}.csv",
                               data=csv_text(["Month", "Gross", "Tax", "Total Deductions", "Net"], rows + [totals]))

    if paid:
        latest = paid[0]
        with st.container(horizontal=True, key="pay_banner", vertical_alignment="center"):
            st.markdown(compact(f"""
            <div class="u pay-l"><small>LATEST NET SALARY</small><b>{money(latest["net"])}</b><span>{latest["month"]} · {latest["status"]}</span></div>
            """), unsafe_allow_html=True)
            st.markdown(compact(f"""
            <div class="u pay-r"><div><small>Gross Salary</small><b>{money(latest["gross"])}</b></div>
            <div><small>Total Deductions</small><b>{money(latest["deductions"])}</b></div></div>
            """), unsafe_allow_html=True)
            try:
                st.download_button("Download latest payslip", data=_pdf(latest["id"]), mime="application/pdf",
                                   file_name=f'payslip-{latest["month"].lower().replace(" ", "-")}.pdf', key="ubp_pay_view")
            except ApiError as exc:
                st.caption(str(exc))
    else:
        st.markdown('<div class="u"><div class="u-card"><div class="u-empty">Your payslips will appear here once your first salary is paid.</div></div></div>',
                    unsafe_allow_html=True)

    salary = me.salary()
    if salary:
        with st.container(key="uc_pay_struct"):
            st.markdown(card_title("Salary structure", f'Monthly, effective from {salary["effective_date"]}'), unsafe_allow_html=True)
            st.markdown(table(["Component", "Amount"], [[label, money(salary[key])] for label, key in STRUCTURE if salary[key]]), unsafe_allow_html=True)

    if years:
        with st.container(key="uc_pay_hist"):
            with st.container(horizontal=True, key="uchead_payhist", vertical_alignment="top"):
                st.markdown(card_title("Payroll history", "Your salary payments and statements"), unsafe_allow_html=True)
                year = st.selectbox("Year", years, label_visibility="collapsed", key="pay_year")
            st.markdown(table(
                ["Month", "Gross Salary", "Deductions", "Net Salary", "Status"],
                [[esc(p["month"]), money(p["gross"]), money(p["deductions"]), money(p["net"]), pill(p["status"])] for p in records if p["year"] == year],
            ), unsafe_allow_html=True)
    if len(paid) > 1:
        with st.container(key="uc_pay_older"):
            st.markdown(card_title("Download another payslip"), unsafe_allow_html=True)
            by_id = {p["id"]: p for p in paid}
            c1, c2 = st.columns([4, 1], vertical_alignment="bottom")
            pid = c1.selectbox("Month", list(by_id), format_func=lambda i: by_id[i]["month"] if i in by_id else "", label_visibility="collapsed", key="pay_older")
            try:
                c2.download_button("Download PDF", data=_pdf(pid), mime="application/pdf", use_container_width=True, key="ubg_pay_older",
                                   file_name=f'payslip-{by_id[pid]["month"].lower().replace(" ", "-")}.pdf')
            except ApiError as exc:
                c2.caption(str(exc))
