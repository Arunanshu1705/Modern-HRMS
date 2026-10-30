"""
Employee > Attendance page.
Stat tiles, trend chart, monthly calendar, searchable attendance history, CSV export.
"""
import calendar
from datetime import date, datetime

import streamlit as st

from utils.ui import (
    HOLIDAYS, card_title, compact, ensure_state, esc, icon, inject_css, month_statuses,
    month_switcher, page_head, pill, stat_cards, table, trend_card,
)

HISTORY = [  # demo rows - replace with a real service call
    ("Mon, Apr 21", "09:08 AM", "06:12 PM", "9h 04m", "Present"),
    ("Fri, Apr 18", "09:24 AM", "06:05 PM", "8h 41m", "Present"),
    ("Thu, Apr 17", "09:42 AM", "06:20 PM", "8h 38m", "Late"),
    ("Wed, Apr 16", "—", "—", "0h 00m", "Absent"),
    ("Tue, Apr 15", "09:11 AM", "06:02 PM", "8h 51m", "Present"),
]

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


def _today_row():
    ci, co = st.session_state.get("checked_in"), st.session_state.get("checked_out")
    if not ci:
        return None
    end = co or datetime.now()
    mins = int((end - ci).total_seconds() // 60)
    return (f"{ci:%a, %b} {ci.day}", f"{ci:%I:%M %p}", f"{co:%I:%M %p}" if co else "—", f"{mins // 60}h {mins % 60:02d}m", "Present")


def _calendar_card(today: date):
    with st.container(key="uc_att_cal"):
        with st.container(horizontal=True, key="uchead_attcal", vertical_alignment="top"):
            st.markdown(card_title("Attendance calendar", "Monthly attendance and work status"), unsafe_allow_html=True)
            year, month = month_switcher("attcal", today)
        statuses = month_statuses(year, month, today)
        cells = "".join(f'<div class="u-dow">{d}</div>' for d in ("Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"))
        for dt in calendar.Calendar(firstweekday=6).itermonthdates(year, month):
            if dt.month != month:
                cells += f'<div class="u-cell dim"><span class="n">{dt.day}</span></div>'
                continue
            s = statuses.get(dt.day)
            label = ""
            if s == "late":
                label = f"Late · 09:{15 + (dt.day * 3) % 40:02d}"
            elif s == "holiday":
                label = "Holiday"
            elif s:
                label = s.capitalize()
            dot = f'<i class="dot-{s}"></i>' if s else ""
            cls = "u-cell today" if dt == today else "u-cell"
            tx = f'<span class="t">{label}</span>' if label else ""
            cells += f'<div class="{cls}"><span class="n">{dt.day}</span>{dot}{tx}</div>'
        st.markdown(compact(f"""
        <div class="u"><div class="u-cal">{cells}</div>
        <div class="u-legend"><span><i class="dot-present"></i>Present</span><span><i class="dot-late"></i>Late</span>
        <span><i class="dot-absent"></i>Absent</span><span><i class="dot-holiday"></i>Holiday</span></div></div>
        """), unsafe_allow_html=True)


def render_attendance():
    ensure_state()
    inject_css(EXTRA_CSS)
    today = datetime.now().date()

    rows_all = list(HISTORY)
    tr = _today_row()
    if tr:
        rows_all.insert(0, tr)
    csv = "Date,Check In,Check Out,Working Hours,Status\n" + "\n".join(",".join(r) for r in rows_all)

    with page_head("Attendance", "Track your attendance and working hours."):
        st.download_button("↓  Export Report", data=csv, file_name="attendance-report.csv", mime="text/csv",
                           key="ubg_att_export")

    st.markdown(stat_cards([
        ("Present Days", "18", "+2 from March", "check", "green"),
        ("Absent Day", "1", "This month", "x", "red"),
        ("Late Days", "2", "Avg. 18 min late", "clock", "amber"),
        ("Working Hours", "148h", "92% of target", "file", "blue"),
    ]), unsafe_allow_html=True)

    st.markdown(trend_card(), unsafe_allow_html=True)
    _calendar_card(today)

    with st.container(key="uc_att_hist"):
        with st.container(horizontal=True, key="uchead_atthist", vertical_alignment="top"):
            st.markdown(card_title("Attendance history", "Your latest check-in records"), unsafe_allow_html=True)
            q = st.text_input("Search dates", placeholder="Search dates", label_visibility="collapsed", key="att_search")
        q = (q or "").strip().lower()
        rows = [r for r in rows_all if not q or q in " ".join(r).lower()]
        st.markdown(table(
            ["Date", "Check In", "Check Out", "Working Hours", "Status"],
            [[esc(r[0]), esc(r[1]), esc(r[2]), esc(r[3]), pill(r[4])] for r in rows],
        ), unsafe_allow_html=True)


render_employee_attendance = render_attendance
