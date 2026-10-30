"""
Employee > Payroll & Payslips page.
Net-salary banner, downloadable payslip / tax statement, payroll history by year.
"""
import streamlit as st

from utils.ui import card_title, compact, ensure_state, esc, inject_css, page_head, pill, table

PAYROLL = {  # demo data - replace with a real service call
    2025: [("April 2025", 7850.00, 1425.00, "Paid"), ("March 2025", 7850.00, 1398.00, "Paid"),
           ("February 2025", 7850.00, 1425.00, "Paid"), ("January 2025", 7850.00, 1412.00, "Paid")],
    2024: [("December 2024", 7500.00, 1380.00, "Paid"), ("November 2024", 7500.00, 1380.00, "Paid"),
           ("October 2024", 7500.00, 1362.00, "Paid")],
}
money = lambda v: f"${v:,.2f}"  # noqa: E731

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


def _payslip_text(row) -> str:
    month, gross, ded, _ = row
    return (f"PEOPLEHUB INC. - PAYSLIP\n{'=' * 34}\nEmployee : John Carter (PH-2048)\nPeriod   : {month}\n"
            f"{'-' * 34}\nGross Salary     {money(gross):>14}\nTotal Deductions {money(ded):>14}\n"
            f"{'-' * 34}\nNET SALARY       {money(gross - ded):>14}\nStatus   : Paid\n")


def render_payroll():
    ensure_state()
    inject_css(EXTRA_CSS)
    latest = PAYROLL[2025][0]
    _, gross, ded, _ = latest

    tax = "PEOPLEHUB INC. - TAX STATEMENT 2025\nEmployee: John Carter (PH-2048)\n" + "\n".join(
        f"{m}: gross {money(g)}, deductions {money(d)}" for m, g, d, _ in PAYROLL[2025])
    with page_head("Payroll & Payslips", "View salary details and download your payslips."):
        st.download_button("↓  Tax Statement", data=tax, file_name="tax-statement-2025.txt", key="ubg_pay_tax")

    with st.container(horizontal=True, key="pay_banner", vertical_alignment="center"):
        st.markdown(compact(f"""
        <div class="u pay-l"><small>CURRENT NET SALARY</small><b>{money(gross - ded)}</b><span>{latest[0]} · {latest[3]}</span></div>
        """), unsafe_allow_html=True)
        st.markdown(compact(f"""
        <div class="u pay-r"><div><small>Gross Salary</small><b>{money(gross)}</b></div>
        <div><small>Total Deductions</small><b>{money(ded)}</b></div></div>
        """), unsafe_allow_html=True)
        st.download_button("View latest payslip", data=_payslip_text(latest), file_name="payslip-april-2025.txt", key="ubp_pay_view")

    with st.container(key="uc_pay_hist"):
        with st.container(horizontal=True, key="uchead_payhist", vertical_alignment="top"):
            st.markdown(card_title("Payroll history", "Your salary payments and statements"), unsafe_allow_html=True)
            year = st.selectbox("Year", sorted(PAYROLL, reverse=True), label_visibility="collapsed", key="pay_year")
        st.markdown(table(
            ["Month", "Gross Salary", "Deductions", "Net Salary", "Status"],
            [[esc(m), money(g), money(d), money(g - d), pill(s)] for m, g, d, s in PAYROLL[year]],
        ), unsafe_allow_html=True)


render_employee_payroll = render_payroll
