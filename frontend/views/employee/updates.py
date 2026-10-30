"""
Employee > Updates: the Announcements and Holidays pages.
"""
import calendar
from datetime import date, datetime

import streamlit as st

from utils.ui import (
    HOLIDAYS, card_title, compact, ensure_state, esc, icon, inject_css, month_switcher, page_head,
)

CATEGORIES = ["All", "Company", "HR", "Events", "Important"]
ANNOUNCEMENTS = [  # demo data - replace with a real service call
    {"cat": "Company", "title": "Quarterly All-Hands Meeting",
     "body": "Join us this Friday for Q1 highlights, team wins, and a look at what's coming next.", "date": "April 18, 2025"},
    {"cat": "Important", "title": "Benefits enrollment closes this week",
     "body": "Review or update your health and wellness benefits before Friday at 5 PM.", "date": "April 16, 2025"},
    {"cat": "Events", "title": "PeopleHub Spring Social",
     "body": "Save the date for an evening of great food, conversations and team celebrations.", "date": "April 12, 2025"},
    {"cat": "HR", "title": "Updated remote work policy",
     "body": "We've refreshed the hybrid-work guidelines. Please review the changes in the policy hub.", "date": "April 8, 2025"},
]
CAT_STYLE = {  # category -> (icon, tile tone, pill class)
    "Company": ("megaphone", "blue", "p-info"), "Important": ("megaphone", "red", "p-bad"),
    "Events": ("calendar", "amber", "p-warn"), "HR": ("user", "green", "p-ok"),
}

EXTRA_CSS = """
<style>
/* announcement filter chips */
.st-key-ann_filter [data-testid="stButtonGroup"] { gap: 12px; }
.st-key-ann_filter [data-testid="stButtonGroup"] button { border: 1px solid #e3e8f0; background: #fff; border-radius: 10px; min-height: 42px; padding: 0 20px; color: #0b1530; }
.st-key-ann_filter [data-testid="stButtonGroup"] button p { font-size: .7rem; font-weight: 700; }
.st-key-ann_filter [data-testid="stButtonGroup"] button[aria-checked="true"], .st-key-ann_filter [data-testid="stButtonGroup"] button[kind$="Active"] { background: #0f2547 !important; border-color: #0f2547; color: #fff !important; }
.st-key-ann_filter [data-testid="stButtonGroup"] button[aria-checked="true"] p, .st-key-ann_filter [data-testid="stButtonGroup"] button[kind$="Active"] p { color: #fff !important; }
.an-row { display: flex; align-items: flex-start; gap: 20px; }
.an-row .u-ico { width: 60px; height: 60px; border-radius: 16px; }
.an-body { flex: 1; min-width: 0; padding-top: 2px; }
.u .an-t { font-size: 1.02rem !important; font-weight: 500 !important; color: #0b1530 !important; margin-top: 12px !important; letter-spacing: -.01em; }
.u .an-b { font-size: .72rem !important; color: #7b879c !important; margin-top: 10px !important; line-height: 1.5 !important; }
.u .an-m { font-size: .6rem !important; color: #a1abbb !important; margin-top: 22px !important; }
.an-go { width: 38px; height: 38px; border-radius: 10px; background: #f1f4f9; color: #64748b; display: flex; align-items: center; justify-content: center; flex-shrink: 0; }
.u-card.an { padding: 22px 24px; }
/* holiday page */
.hd-cal { display: grid; grid-template-columns: repeat(7, 1fr); gap: 8px; margin-top: 26px; }
.hd-dow { font-size: .62rem; font-weight: 700; color: #6b7a90; padding: 0 4px 4px 4px; }
.hd-cell { position: relative; height: 74px; border: 1px solid #e8edf5; border-radius: 10px; padding: 10px 12px; background: #fff; }
.hd-cell .n { font-size: .7rem; font-weight: 600; color: #1e293b; }
.hd-cell .t { position: absolute; left: 10px; right: 8px; bottom: 8px; font-size: .54rem; font-weight: 600; color: #6d4aff; line-height: 1.2; }
.hd-cell i { position: absolute; right: 10px; top: 10px; width: 5px; height: 5px; border-radius: 50%; background: #7c4dff; }
.hd-cell.dim { background: #fbfcfe; } .hd-cell.dim .n { color: #c1c9d6; }
.hd-cell.hol { background: #f6f2ff; border-color: #e3d9ff; }
.hd-cell.today { background: #2563eb; border-color: #2563eb; box-shadow: 0 8px 18px rgba(37,99,235,.3); } .hd-cell.today .n { color: #fff; font-weight: 700; }
.hd-row { display: flex; align-items: center; gap: 16px; padding: 18px 0; border-bottom: 1px solid #edf1f7; }
.hd-row:last-child { border-bottom: none; }
.hd-date { width: 48px; height: 48px; border-radius: 12px; background: #edf3ff; color: #2563eb; display: flex; flex-direction: column; align-items: center; justify-content: center; flex-shrink: 0; }
.hd-date b { font-size: .95rem; line-height: 1; font-weight: 800; } .hd-date span { font-size: .48rem; font-weight: 800; margin-top: 3px; letter-spacing: .04em; }
.hd-name { font-size: .76rem; font-weight: 700; color: #0b1530; } .hd-type { font-size: .62rem; color: #8b96a8; margin-top: 4px; }
.hd-row .u-pill { margin-left: auto; }
.hd-row.past { opacity: .5; }
[class*="st-key-hd_year"] { width: 130px !important; flex: 0 0 auto !important; }
[class*="st-key-hd_year"] div[data-baseweb="select"] > div { border: 1px solid #e3e8f0 !important; border-radius: 10px !important; background: #fff !important; min-height: 40px; font-size: .72rem; }
</style>
"""


def render_announcements():
    ensure_state()
    inject_css(EXTRA_CSS)
    with page_head("Announcements", "Stay informed with the latest news from across the company."):
        pass

    with st.container(key="ann_filter"):
        choice = st.segmented_control("Category", CATEGORIES, default="All", label_visibility="collapsed", key="ann_cat")
    choice = choice or "All"
    items = [a for a in ANNOUNCEMENTS if choice == "All" or a["cat"] == choice]
    if not items:
        st.markdown('<div class="u"><div class="u-card"><div class="u-empty">No announcements in this category.</div></div></div>',
                    unsafe_allow_html=True)
    for a in items:
        ic, tone, pc = CAT_STYLE[a["cat"]]
        st.markdown(compact(f"""
        <div class="u"><div class="u-card an"><div class="an-row">
        <div class="u-ico c-{tone}">{icon(ic, 26)}</div>
        <div class="an-body"><span class="u-pill {pc}">{esc(a["cat"].upper())}</span>
        <h3 class="an-t">{esc(a["title"])}</h3><p class="an-b">{esc(a["body"])}</p>
        <p class="an-m">By People &amp; Culture · {esc(a["date"])}</p></div>
        <div class="an-go">{icon("chev", 18)}</div></div></div></div>
        """), unsafe_allow_html=True)


def render_holidays():
    ensure_state()
    inject_css(EXTRA_CSS)
    today = datetime.now().date()

    with page_head("Holidays", "Plan ahead with the company holiday calendar."):
        year_sel = st.selectbox("Year", [today.year, today.year - 1], label_visibility="collapsed", key="hd_year")
    base = today if year_sel == today.year else date(year_sel, 1, 1)

    left, right = st.columns([66, 34], gap="medium")
    with left:
        with st.container(key="uc_hd_cal"):
            with st.container(horizontal=True, key="uchead_hdcal", vertical_alignment="center"):
                st.markdown(card_title("Holiday calendar"), unsafe_allow_html=True)
                year, month = month_switcher(f"hd{year_sel}", base)
            cells = "".join(f'<div class="hd-dow">{d}</div>' for d in ("Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"))
            for dt in calendar.Calendar(firstweekday=6).itermonthdates(year, month):
                if dt.month != month:
                    cells += f'<div class="hd-cell dim"><span class="n">{dt.day}</span></div>'
                    continue
                h = HOLIDAYS.get((dt.month, dt.day))
                cls = "hd-cell today" if dt == today else "hd-cell hol" if h else "hd-cell"
                extra = f'<i></i><span class="t">{esc(h[0])}</span>' if h and dt != today else ""
                cells += f'<div class="{cls}"><span class="n">{dt.day}</span>{extra}</div>'
            st.markdown(f'<div class="u"><div class="hd-cal">{cells}</div></div>', unsafe_allow_html=True)

    with right:
        with st.container(key="uc_hd_list"):
            st.markdown(card_title("Upcoming holidays", "Managed by People & Culture"), unsafe_allow_html=True)
            rows = ""
            for (m, d), (name, typ) in sorted(HOLIDAYS.items()):
                if date(year_sel, m, d) < today:
                    continue
                rows += (f'<div class="hd-row"><div class="hd-date"><b>{d:02d}</b><span>{calendar.month_abbr[m].upper()}</span></div>'
                         f'<div><div class="hd-name">{esc(name)}</div><div class="hd-type">{esc(typ)}</div></div>'
                         f'<span class="u-pill p-blue">{calendar.month_abbr[m]}</span></div>')
            if not rows:
                rows = '<div class="u-empty">No more holidays this year.</div>'
            st.markdown(f'<div class="u" style="margin-top:14px">{rows}</div>', unsafe_allow_html=True)


render_employee_announcements = render_announcements
render_employee_holidays = render_holidays
