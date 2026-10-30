"""
HR / Admin > Overview. Stat tiles, workforce chart, needs-attention list, people by department,
recent leave requests. Every tile / row / link opens the matching admin module.
"""
from datetime import datetime

import streamlit as st

from utils import store
from utils.admin_layout import abtn, act, acts, admin_head, admin_name
from utils.ui import card_title, compact, esc, go_to, icon, inject_css, pill, table

EXTRA_CSS = """
<style>
[class*="st-key-ao_range"] { width: 150px !important; flex: 0 0 auto !important; }
[class*="st-key-ao_range"] [data-testid="stSelectbox"] [role="group"], [class*="st-key-ao_range"] div[data-baseweb="select"] > div { min-height: 36px !important; font-size: .68rem; background: #f4f6fa !important; border-color: #f4f6fa !important; }
[class*="st-key-uc_ao_"] { height: 100%; }
[class*="st-key-uc_ao_leave"] .u-table th, [class*="st-key-uc_ao_leave"] .u-table td { white-space: nowrap; padding-left: 10px; padding-right: 10px; }
[class*="st-key-uc_ao_leave"] .u { overflow-x: auto; }
</style>
"""
DEPT_COLORS = ["#2563eb", "#7c3aed", "#14b8a6", "#f59e0b", "#ec4899"]
RANGES = {"Last 3 months": 3, "Last 6 months": 6, "Last 12 months": 12}


def _area_chart(labels, vals, W: int = 900, H: int = 290) -> str:
    x0, x1, top, bot = 48, W - 48, 30, H - 52
    lo, hi = min(vals) - (max(vals) - min(vals)) * 0.35 - 1, max(vals) + (max(vals) - min(vals)) * 0.12 + 1
    ys = lambda v: bot - (v - lo) / (hi - lo) * (bot - top)  # noqa: E731
    n = len(vals)
    xs = [x0 + i * (x1 - x0) / (n - 1) for i in range(n)]
    pts = list(zip(xs, [ys(v) for v in vals]))
    d = f"M {pts[0][0]:.1f} {pts[0][1]:.1f}"
    for i in range(n - 1):
        p0, p1, p2 = pts[i - 1] if i else pts[i], pts[i], pts[i + 1]
        p3 = pts[i + 2] if i + 2 < n else p2
        c1 = (p1[0] + (p2[0] - p0[0]) / 6, p1[1] + (p2[1] - p0[1]) / 6)
        c2 = (p2[0] - (p3[0] - p1[0]) / 6, p2[1] - (p3[1] - p1[1]) / 6)
        d += f" C {c1[0]:.1f} {c1[1]:.1f}, {c2[0]:.1f} {c2[1]:.1f}, {p2[0]:.1f} {p2[1]:.1f}"
    area = f"{d} L {pts[-1][0]:.1f} {bot} L {pts[0][0]:.1f} {bot} Z"
    grid = "".join(f'<line x1="{x0}" x2="{x1}" y1="{top + k * (bot - top) / 3:.1f}" y2="{top + k * (bot - top) / 3:.1f}" stroke="#eef1f7"/>' for k in range(4))
    dots = "".join(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="4.5" fill="#2563eb" stroke="#fff" stroke-width="2"><title>{lb}: {v}</title></circle>'
                   for (px, py), lb, v in zip(pts, labels, vals))
    if n > 8:  # many points: only dot the ends to keep it clean
        dots = "".join(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="4.5" fill="#2563eb" stroke="#fff" stroke-width="2"><title>{lb}: {v}</title></circle>'
                       for k, ((px, py), lb, v) in enumerate(zip(pts, labels, vals)) if k % 2 == 0 or k == n - 1)
    xl = "".join(f'<text x="{px:.1f}" y="{H - 14}" font-size="12" fill="#98a2b3" text-anchor="middle">{lb}</text>' for (px, _), lb in zip(pts, labels))
    return (f'<svg class="a-svg" viewBox="0 0 {W} {H}" xmlns="http://www.w3.org/2000/svg"><defs><linearGradient id="aog" x1="0" y1="0" x2="0" y2="1">'
            f'<stop offset="0" stop-color="#2563eb" stop-opacity=".18"/><stop offset="1" stop-color="#2563eb" stop-opacity=".01"/></linearGradient></defs>'
            f'{grid}<path d="{area}" fill="url(#aog)"/><path d="{d}" fill="none" stroke="#2563eb" stroke-width="2.6" stroke-linecap="round"/>{dots}{xl}</svg>')


def _open_dept(label: str) -> None:
    st.session_state["emp_f_dept"] = label
    go_to("Employees")


def render_admin_dashboard():
    inject_css(EXTRA_CSS)
    t, a, o = store.totals(), store.attention(), store.get_store()["org"]
    active, assigned = store.project_stats()
    hour = datetime.now().hour
    greet = "Good morning" if hour < 12 else "Good afternoon" if hour < 18 else "Good evening"
    admin_head(f"{greet}, {admin_name().split()[0]}", "Here's what needs your attention across PeopleHub today.")

    arrow = '<span class="arr"><svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="M7 17 17 7M8 7h9v9"/></svg></span>'
    tiles = [("Total Employees", t["total"], f'+{t["new_quarter"]} this month', "#e8f0ff", "#4f86f7", "employees"),
             ("Present Today", t["present"], f'{t["pct_present"]} attendance', "#e3f8ee", "#3dbb98", "attendance"),
             ("On Leave", t["on_leave"], f'{a["leave"]} requests pending', "#f1eaff", "#9f6bf0", "leave"),
             ("Active Projects", active, f"{assigned} employees assigned", "#fff3dc", "#f0a93b", "projects")]
    cells = "".join(
        f'<div class="a-stat link ago go-{g}"><div class="blob" style="background:{bg}"><i style="background:{fg}"></i></div>'
        f'<div class="tx"><small>{esc(l)}</small><b>{v}</b><span class="n">{esc(n)}</span></div>{arrow}</div>' for l, v, n, bg, fg, g in tiles)
    st.markdown(compact(f'<div class="u"><div class="a-stats">{cells}</div></div>'), unsafe_allow_html=True)

    left, right = st.columns([2, 1], gap="medium")
    with left:
        with st.container(key="uc_ao_work"):
            with st.container(horizontal=True, key="uchead_aowork", vertical_alignment="top"):
                st.markdown(card_title("Workforce overview", "Headcount growth over the selected period"), unsafe_allow_html=True)
                rng = st.selectbox("Range", list(RANGES), index=1, label_visibility="collapsed", key="ao_range")
            labels, vals = store.headcount_series(RANGES[rng])
            growth = (vals[-1] - vals[0]) / vals[0] * 100
            st.markdown(compact(f"""<div class="u">{_area_chart(labels, vals)}
            <div class="a-foot3"><div><small>CURRENT HEADCOUNT</small><b>{vals[-1]}</b></div>
            <div><small>{RANGES[rng]} MONTH GROWTH</small><b class="g">{growth:+.1f}%</b></div>
            <div><small>AVG. TENURE</small><b>{esc(o["avg_tenure"].replace(" yrs", " years"))}</b></div></div></div>"""), unsafe_allow_html=True)
    with right:
        with st.container(key="uc_ao_att"):
            st.markdown(card_title("Needs attention", "Items waiting for your review"), unsafe_allow_html=True)
            rows = [(a["leave"], "Leave requests", "Awaiting approval", "leave"), (a["timesheet"], "Timesheet flags", "Require correction", "attendance"),
                    (a["payroll"], "Payroll changes", "Before cut-off", "payroll"), (a["starters"], "New starters", "Complete onboarding", "employees")]
            html = "".join(
                f'<div class="a-att ago go-{g}"><div class="cnt{"" if n else " z"}">{n}</div><div><b>{esc(tt)}</b><span class="s">{esc(s)}</span></div>'
                f'<span class="ch">{icon("chev", 16)}</span></div>' for n, tt, s, g in rows)
            st.markdown(f'<div class="u" style="margin-top:12px">{html}</div>', unsafe_allow_html=True)

    left, right = st.columns([2, 1], gap="medium")
    with left:
        with st.container(key="uc_ao_dept"):
            with st.container(horizontal=True, key="uchead_aodept", vertical_alignment="top"):
                st.markdown(card_title("People by department", "Current employee distribution"), unsafe_allow_html=True)
                st.markdown('<div class="u"><span class="a-link ago go-employees">View all</span></div>', unsafe_allow_html=True)
            br = store.dept_breakdown()
            mx = max(c for _, c in br)
            html = ""
            for i, (lab, c) in enumerate(br):
                html += (f'<div class="a-dept aact aact-dept_{i}"><span class="nm"><i style="background:{DEPT_COLORS[i]}"></i>{esc(lab)}</span>'
                         f'<span class="bar"><i style="width:{c / mx * 100:.0f}%;background:{DEPT_COLORS[i]}"></i></span><b>{c}</b>'
                         f'<span class="p">{c / t["total"] * 100:.0f}%</span></div>')
            st.markdown(f'<div class="u" style="margin-top:10px">{html}</div>', unsafe_allow_html=True)
    with right:
        with st.container(key="uc_ao_leave"):
            with st.container(horizontal=True, key="uchead_aoleave", vertical_alignment="top"):
                st.markdown(card_title("Recent leave requests", "Latest employee applications"), unsafe_allow_html=True)
                st.markdown('<div class="u"><span class="a-link ago go-leave">View all</span></div>', unsafe_allow_html=True)
            recent = store.leave_list()[:3]
            st.markdown(table(["Employee", "Date", "Status"],
                              [[f'<span class="a-name">{esc(r["emp"])}</span><br><span style="font-size:.62rem;color:#8b96a8">{esc(r["type"])}</span>', esc(store.fmt_range(r)), pill(r["status"])]
                               for r in recent]), unsafe_allow_html=True)

    with acts():
        for i, (lab, _) in enumerate(store.dept_breakdown()):
            act(f"dept_{i}", _open_dept, lab)


render_admin_overview = render_admin_dashboard
