"""
Employee > Attendance page.
Check in / out, stat tiles, trend chart, monthly calendar, searchable history, CSV export.
"""
import calendar
from datetime import date

import streamlit as st

from services.api_client import guarded
from utils import me
from utils.admin_layout import csv_text
from utils.store import clock12, fmt_hours
from utils.ui import (
    card_title, compact, ensure_state, esc, inject_css, month_switcher, page_head, pill,
    stat_cards, table, trend_card,
)

LABELS = {"present": "Present", "late": "Late", "half_day": "Half Day", "absent": "Absent", "on_leave": "On Leave", "holiday": "Holiday"}
DOTS = {"present": "present", "late": "late", "half_day": "late", "absent": "absent", "holiday": "holiday", "on_leave": "holiday"}

EXTRA_CSS = """
<style>
.u-cal { display: grid; grid-template-columns: repeat(7, 1fr); gap: 8px; margin-top: 24px; }
.u-dow { font-size: .62rem; font-weight: 700; color: #6b7a90; padding: 0 4px 6px 4px; }
.u-cell { position: relative; height: 78px; border: 1px solid #e8edf5; border-radius: 10px; padding: 10px 12px; background: #fff; }
.u-cell .n { font-size: .7rem; font-weight: 600; color: #1e293b; }
.u-cell .t { position: absolute; left: 12px; bottom: 9px; font-size: .56rem; color: #8b96a8; }
.u-cell i { position: absolute; right: 10px; top: 10px; width: 5px; height: 5px; border-radius: 50%; }
.u-cell.dim { background: #fbfcfe; } .u-cell.dim .n { color: #c1c9d6; }
.u-cell.today { background: #2563eb; border-color: #2563eb; box-shadow: 0 8px 18px rgba(37,99,235,.3); }
.u-cell.today .n { color: #fff; font-weight: 700; } .u-cell.today .t { color: rgba(255,255,255,.85); }
[class*="st-key-att_search"] { width: 260px !important; flex: 0 0 auto !important; }
[class*="st-key-att_search"] input { padding-left: 38px !important; font-size: .72rem; background-repeat: no-repeat; background-position: 12px center; background-size: 16px;
  background-image: url("data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' width='16' height='16' viewBox='0 0 24 24' fill='none' stroke='%237b879c' stroke-width='1.8' stroke-linecap='round' stroke-linejoin='round'><circle cx='11' cy='11' r='8'/><path d='m21 21-4.3-4.3'/></svg>"); }
[class*="st-key-att_search"] div[data-baseweb="input"] { border: 1px solid #e3e8f0 !important; border-radius: 10px !important; background: #fff !important; height: 42px; }
</style>
"""


def _calendar_card(today: date):
    with st.container(key="uc_att_cal"):
        with st.container(horizontal=True, key="uchead_attcal", vertical_alignment="top"):
            st.markdown(card_title("Attendance calendar", "Monthly attendance and work status"), unsafe_allow_html=True)
            year, month = month_switcher("attcal", today)
        days = me.month_days(year, month)
        cells = "".join(f'<div class="u-dow">{d}</div>' for d in ("Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"))
        for dt in calendar.Calendar(firstweekday=6).itermonthdates(year, month):
            if dt.month != month:
                cells += f'<div class="u-cell dim"><span class="n">{dt.day}</span></div>'
                continue
            d = days[dt]
            s = d["status"]
            label = LABELS.get(s, "")
            if s == "late" and d["in"]:
                label = f'Late · {d["in"]}'
            dot = f'<i class="dot-{DOTS[s]}"></i>' if s else ""
            cls = "u-cell today" if dt == today else "u-cell"
            tx = f'<span class="t">{label}</span>' if label else ""
            cells += f'<div class="{cls}"><span class="n">{dt.day}</span>{dot}{tx}</div>'
        st.markdown(compact(f"""
        <div class="u"><div class="u-cal">{cells}</div>
        <div class="u-legend"><span><i class="dot-present"></i>Present</span><span><i class="dot-late"></i>Late</span>
        <span><i class="dot-absent"></i>Absent</span><span><i class="dot-holiday"></i>Holiday / leave</span></div></div>
        """), unsafe_allow_html=True)


def _hours(d: dict, today: date) -> str:
    if d["in"] and not d["out"]:
        return "In progress" if d["date"] == today else "Missing check-out"
    return fmt_hours(d["hours"])


def render_attendance():
    ensure_state()
    inject_css(EXTRA_CSS)
    today = date.today()
    history = me.history()
    rows_all = [(f'{d["date"]:%a, %b} {d["date"].day}, {d["date"].year}', clock12(d["in"]), clock12(d["out"]), _hours(d, today), LABELS[d["status"]])
                for d in history]
    headers = ["Date", "Check In", "Check Out", "Working Hours", "Status"]

    checked_in, checked_out = me.today_punch()
    with page_head("Attendance", "Track your attendance and working hours."):
        if not checked_in:
            st.button("Check in", key="ubp_att_in", on_click=guarded(me.check_in))
        elif not checked_out:
            st.button("Check out", key="ubp_att_out", on_click=guarded(me.check_out))
        st.download_button("↓  Export Report", data=csv_text(headers, rows_all), file_name="attendance-report.csv", mime="text/csv",
                           key="ubg_att_export")

    month = {k: v for k, v in me.month_days(today.year, today.month).items() if k <= today}
    c = me.counts(month)
    rate = me.rate(c)
    hours = sum(d["hours"] for d in month.values())
    st.markdown(stat_cards([
        ("Present Days", sum(c[s] for s in me.ATTENDED), "This month, late days included", "check", "green"),
        ("Absent Days", c["absent"], "This month", "x", "red"),
        ("Late Days", c["late"], "This month", "clock", "amber"),
        ("Working Hours", f"{hours:.0f}h", f"{rate:.0f}% attendance this month" if rate is not None else "No working days yet", "file", "blue"),
    ]), unsafe_allow_html=True)

    st.markdown(trend_card(me.trend()), unsafe_allow_html=True)
    _calendar_card(today)

    with st.container(key="uc_att_hist"):
        with st.container(horizontal=True, key="uchead_atthist", vertical_alignment="top"):
            st.markdown(card_title("Attendance history", "Your records of the last 45 days"), unsafe_allow_html=True)
            q = st.text_input("Search dates", placeholder="Search dates", label_visibility="collapsed", key="att_search")
        q = (q or "").strip().lower()
        rows = [r for r in rows_all if not q or q in " ".join(r).lower()]
        st.markdown(table(headers, [[esc(r[0]), esc(r[1]), esc(r[2]), esc(r[3]), pill(r[4])] for r in rows]), unsafe_allow_html=True)
