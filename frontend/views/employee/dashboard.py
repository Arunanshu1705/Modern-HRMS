"""
Employee Dashboard for PeopleHub HRMS.

Renders the dashboard *content area* only (greeting, stat cards, today's attendance,
attendance calendar, trend chart, leave requests, quick access, announcements, AI card).
The sidebar / top bar / floating AI button belong to the app shell.

Usage:
    from views.dashboard import render_dashboard
    render_dashboard()

All demo numbers live in the MOCK section below - swap them for real service calls.
"""
import calendar
import html as html_lib
from datetime import date, datetime

import streamlit as st

# ======================================================================================
# MOCK DATA  (replace with real service calls)
# ======================================================================================
WEATHER = "24°C, Sunny"
LEAVE_BALANCE = {"remaining": 12, "total": 24}
NEXT_HOLIDAY = {"date": "May 1, 2025", "name": "Labor Day", "in_days": 11}
PAYSLIP = {"period": "April 2025", "note": "Latest payslip is ready"}
SHIFT = {"name": "Morning Shift", "place": "Office", "hours": 8}

TREND = {  # monthly attendance rate (%)
    "labels": ["Nov", "Dec", "Jan", "Feb", "Mar", "Apr"],
    "values": [77.5, 84.5, 80.5, 92.5, 91.0, 95.5],
    "target": 95,
    "avg": "89.6%", "avg_delta": "+2.3%",
    "best_month": "April", "best_value": "96%",
    "streak": "12 days",
    "vs_target": "-5.4%",
}
LEAVE_REQUESTS = [
    {"title": "Annual Leave", "when": "Apr 24 - Apr 26", "status": "Approved", "icon": "send"},
    {"title": "Work from Home", "when": "May 2, 2025", "status": "Pending", "icon": "clock"},
    {"title": "Sick Leave", "when": "Mar 18, 2025", "status": "Approved", "icon": "calendar"},
]
ANNOUNCEMENT = {
    "tag": "COMPANY NEWS",
    "title": "Quarterly All-Hands Meeting",
    "body": "Join us this Friday for Q1 highlights, team wins, and what's coming next.",
    "meta": "April 18, 2025 · 2 min read",
}
HOLIDAYS = {(5, 1), (1, 26), (8, 15), (10, 2), (12, 25)}  # (month, day) shown as purple dots


def get_month_statuses(year: int, month: int, today: date) -> dict:
    """day -> 'present' | 'late' | 'absent' | 'holiday'. Demo logic, replace with real data."""
    out = {}
    for d in range(1, calendar.monthrange(year, month)[1] + 1):
        dt = date(year, month, d)
        if (month, d) in HOLIDAYS:
            out[d] = "holiday"
        elif dt.weekday() >= 5 or dt > today:
            continue
        elif d % 13 == 0:
            out[d] = "absent"
        elif d % 7 == 2:
            out[d] = "late"
        else:
            out[d] = "present"
    return out


def get_leave_requests(limit: int = 3) -> list:
    """Recent leave requests. Reads st.session_state.leave_requests (list of dicts with the keys
    'Leave Type', 'Date Range', 'Status' - the same shape the Leave page uses); falls back to mock data."""
    rows = st.session_state.get("leave_requests")
    if not rows:
        return LEAVE_REQUESTS[:limit]
    icons = {"annual": "send", "work": "clock", "sick": "calendar"}
    out = []
    for r in rows[:limit]:
        kind = str(r.get("Leave Type", "")).lower()
        out.append({
            "title": r.get("Leave Type", "Leave"),
            "when": str(r.get("Date Range", "")).replace("–", "-"),
            "status": r.get("Status", "Pending"),
            "icon": next((v for k, v in icons.items() if kind.startswith(k)), "file"),
        })
    return out


# ======================================================================================
# ICONS (lucide-style, stroke based)
# ======================================================================================
ICONS = {
    "check": '<polyline points="20 6 9 17 4 12"/>',
    "send": '<path d="m22 2-7 20-4-9-9-4Z"/><path d="M22 2 11 13"/>',
    "calendar": '<rect x="3" y="4" width="18" height="18" rx="2"/><path d="M16 2v4M8 2v4M3 10h18"/>',
    "file": '<path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><path d="M14 2v6h6M16 13H8M16 17H8M10 9H8"/>',
    "chev": '<path d="m9 18 6-6-6-6"/>',
    "clock": '<circle cx="12" cy="12" r="10"/><path d="M12 6v6l4 2"/>',
    "megaphone": '<path d="m3 11 18-5v12L3 14v-3z"/><path d="M11.6 16.8a3 3 0 1 1-5.8-1.6"/>',
    "user": '<path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2"/><circle cx="12" cy="7" r="4"/>',
    "award": '<circle cx="12" cy="8" r="6"/><path d="M15.477 12.89 17 22l-5-3-5 3 1.523-9.11"/>',
    "sparkles": '<path d="M12 3l1.9 5.1L19 10l-5.1 1.9L12 17l-1.9-5.1L5 10l5.1-1.9z"/><path d="M19 15l.7 1.8 1.8.7-1.8.7L19 20l-.7-1.8-1.8-.7 1.8-.7z"/>',
    "plus": '<path d="M12 5v14M5 12h14"/>',
}


def icon(name: str, size: int = 20, color: str = "currentColor", sw: float = 1.8) -> str:
    return (
        f'<svg width="{size}" height="{size}" viewBox="0 0 24 24" fill="none" stroke="{color}" '
        f'stroke-width="{sw}" stroke-linecap="round" stroke-linejoin="round">{ICONS[name]}</svg>'
    )


def _compact(s: str) -> str:
    """Strip indentation / blank lines so Markdown never turns HTML into a code block."""
    return "\n".join(line.strip() for line in s.splitlines() if line.strip())


# ======================================================================================
# CSS
# ======================================================================================
CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Manrope:wght@400;500;600;700;800&display=swap');

.stApp { background: #f6f8fc !important; }
.block-container, [data-testid="stMainBlockContainer"] { padding: 28px 36px 48px 36px !important; max-width: 100% !important; }
.pd, .pd * , [class*="st-key-pc_"], [class*="st-key-pc_"] * { font-family: 'Manrope', -apple-system, 'Segoe UI', sans-serif; }
.pd * { box-sizing: border-box; }
.pd h1, .pd h2, .pd h3, .pd p { margin: 0 !important; padding: 0 !important; }
[data-testid="stVerticalBlock"] { gap: 24px; }
[data-testid="stHorizontalBlock"] { gap: 24px !important; }

/* ---------- shared card look ---------- */
.pd-card, [class*="st-key-pc_"] {
  background: #fff; border: 1px solid #e8edf5; border-radius: 18px; box-shadow: 0 1px 3px rgba(15,23,42,.04);
}
.pd-card { padding: 24px; }
[class*="st-key-pc_"] { padding: 24px; }
.pd-ctitle { font-size: 1.02rem !important; font-weight: 700 !important; color: #0b1530 !important; letter-spacing: -.01em; }
.pd-csub { font-size: .7rem !important; color: #7b879c !important; margin-top: 5px !important; }
.go { cursor: pointer; }
.pd-stat.go, .pd-qt.go, .pd-ai.go, .pd-ann.go { transition: transform .15s, box-shadow .15s, border-color .15s; }
.pd-stat.go:hover { transform: translateY(-2px); box-shadow: 0 10px 26px rgba(40,70,160,.12); border-color: #cdd9f3; }
.pd-stat.go:hover .pd-stat-go { background: #e6edff; color: #2748d8; }
.pd-qt.go:hover { transform: translateY(-1px); box-shadow: 0 6px 16px rgba(40,70,160,.10); }
.pd-link.go:hover { text-decoration: underline; }
.pd-link { font-size: .7rem; font-weight: 700; color: #2748d8; display: inline-flex; align-items: center; gap: 4px; }
.pd-head { display: flex; justify-content: space-between; align-items: flex-start; }
.pd-ico {
  width: 40px; height: 40px; border-radius: 11px; display: flex; align-items: center; justify-content: center; flex-shrink: 0;
}
.c-purple { background: #f0eaff; color: #7c4dff; }
.c-blue   { background: #e8f0ff; color: #2563eb; }
.c-teal   { background: #dff7f5; color: #0fa89c; }
.c-amber  { background: #fff3dc; color: #f59e0b; }
.c-green  { background: #e3f8ee; color: #10b981; }
.c-gray   { background: #f1f4f9; color: #64748b; }

/* ---------- greeting ---------- */
.pd-top { display: flex; justify-content: space-between; align-items: flex-start; margin-bottom: 4px; }
.pd-eyebrow { font-size: .62rem; font-weight: 800; letter-spacing: .2em; color: #2563eb; margin-bottom: 14px; }
.pd .pd-hello { font-size: 2.1rem !important; font-weight: 700 !important; letter-spacing: -.035em; color: #0b1530 !important; line-height: 1.15 !important; }
.pd .pd-hello-sub { font-size: .86rem !important; color: #6b7a90 !important; margin-top: 12px !important; }
.pd-date { display: flex; align-items: center; gap: 14px; background: #fff; border: 1px solid #e8edf5; border-radius: 16px; padding: 12px 20px 12px 12px; box-shadow: 0 1px 3px rgba(15,23,42,.04); }
.pd-datebox { width: 52px; height: 52px; border-radius: 12px; background: #eaf0ff; display: flex; flex-direction: column; align-items: center; justify-content: center; color: #2563eb; }
.pd-datebox b { font-size: 1.25rem; line-height: 1; font-weight: 800; }
.pd-datebox span { font-size: .5rem; font-weight: 800; letter-spacing: .08em; margin-top: 3px; }
.pd-date-main { font-size: .78rem; font-weight: 700; color: #0b1530; }
.pd-date-sub { font-size: .66rem; color: #7b879c; margin-top: 4px; }

/* ---------- stat cards ---------- */
.pd-stats { display: grid; grid-template-columns: repeat(4, 1fr); gap: 24px; margin: 28px 0 0 0; }
.pd-stat { position: relative; display: flex; align-items: center; gap: 16px; padding: 24px 22px; overflow: hidden; }
.pd-stat .pd-ico { width: 52px; height: 52px; border-radius: 14px; }
.pd-stat-body { flex: 1; min-width: 0; }
.pd-stat-label { font-size: .56rem; font-weight: 800; letter-spacing: .14em; color: #7b879c; }
.pd-stat-value { font-size: 1.12rem; font-weight: 700; color: #0b1530; margin: 6px 0 4px 0; letter-spacing: -.01em; }
.pd-stat-note { font-size: .66rem; color: #8b96a8; }
.pd-stat-go { width: 34px; height: 34px; border-radius: 9px; background: #f1f4f9; color: #8b96a8; display: flex; align-items: center; justify-content: center; flex-shrink: 0; }
.pd-bar { position: absolute; left: 0; bottom: 0; height: 3px; background: linear-gradient(90deg,#7c4dff,#9b7bff); border-radius: 0 3px 0 0; }

/* ---------- today's attendance (keyed container) ---------- */
[class*="st-key-pc_att"] {
  min-height: 533px; padding: 24px 24px 24px 24px; color: #fff; position: relative; overflow: hidden; border: none;
  background: linear-gradient(150deg, #0e5a7a 0%, #0c7482 45%, #0d8a6e 100%);
  box-shadow: 0 10px 28px rgba(14,100,120,.25);
}
.st-key-pc_att_notin { background: linear-gradient(150deg, #123e72 0%, #0e5d84 50%, #0b7a7d 100%); }
[class*="st-key-pc_att"]::before { content: ""; position: absolute; right: -70px; top: -70px; width: 190px; height: 190px; border-radius: 50%; background: rgba(255,255,255,.07); pointer-events: none; }
.pd-att-head { display: flex; justify-content: space-between; align-items: flex-start; }
.pd-att-title { font-size: .7rem; font-weight: 800; letter-spacing: .06em; color: #fff; }
.pd-att-date { font-size: .66rem; color: rgba(255,255,255,.8); margin-top: 6px; }
.pd-chip { background: rgba(255,255,255,.16); border: 1px solid rgba(255,255,255,.2); color: #fff; font-size: .6rem; font-weight: 700; padding: 6px 12px; border-radius: 999px; }
.pd-shift { display: flex; justify-content: space-between; align-items: center; margin: 14px 0 12px 0; }
.pd-shift-l { display: flex; align-items: center; gap: 8px; font-size: .72rem; font-weight: 700; color: #fff; }
.pd-time { background: rgba(255,255,255,.08); border: 1px solid rgba(255,255,255,.14); border-radius: 14px; text-align: center; padding: 16px 0 16px 0; margin-bottom: 12px; }
.pd-time small { display: block; font-size: .6rem; font-weight: 700; color: rgba(255,255,255,.85); letter-spacing: .02em; }
.pd-time b { display: block; font-size: 2.1rem; font-weight: 800; letter-spacing: -.02em; margin-top: 6px; color: #fff; }
.pd-io { display: grid; grid-template-columns: 1fr 1fr; gap: 12px; margin-bottom: 12px; }
.pd-iob { background: rgba(255,255,255,.08); border: 1px solid rgba(255,255,255,.14); border-radius: 12px; padding: 12px 14px 10px 14px; }
.pd-iob small { display: block; font-size: .56rem; font-weight: 800; letter-spacing: .06em; color: rgba(255,255,255,.85); }
.pd-iob b { display: block; font-size: .92rem; font-weight: 800; margin: 6px 0 4px 0; color: #fff; }
.pd-iob span { font-size: .58rem; color: rgba(255,255,255,.65); }
.pd-work { background: rgba(255,255,255,.08); border: 1px solid rgba(255,255,255,.14); border-radius: 12px; padding: 10px 12px 8px 12px; margin-top: 12px; }
.pd-work-top { display: flex; justify-content: space-between; align-items: center; font-size: .62rem; font-weight: 700; color: #fff; }
.pd-work-top span:first-child { display: flex; align-items: center; gap: 7px; }
.pd-track { height: 5px; border-radius: 99px; background: rgba(255,255,255,.2); margin: 8px 0 6px 0; overflow: hidden; }
.pd-track i { display: block; height: 100%; border-radius: 99px; background: #34d399; }
.pd-work small { font-size: .56rem; color: rgba(255,255,255,.7); }

[class*="st-key-pc_att"] [data-testid="stVerticalBlock"] { gap: 0 !important; }
[class*="st-key-pc_att"] [data-testid="stElementContainer"], [class*="st-key-pc_att"] [data-testid="stMarkdown"] { margin: 0 !important; }
[class*="st-key-pc_att"] [data-testid="stButton"] button {
  width: 100%; height: 50px; border: none; border-radius: 12px; font-weight: 700;
}
.st-key-btn_checkout button { background: #fff !important; color: #0e5a7a !important; }
.st-key-btn_checkin  button { background: #12d26b !important; color: #052e1a !important; box-shadow: 0 6px 18px rgba(18,210,107,.35); }
[class*="st-key-pc_att"] [data-testid="stButton"] button p { font-size: .72rem !important; font-weight: 700 !important; }


/* ---------- calendar ---------- */
.st-key-pc_cal { min-height: 533px; }
.st-key-pc_cal [data-testid="stVerticalBlock"] { gap: 0 !important; }
.st-key-cal_head { align-items: flex-start !important; justify-content: space-between !important; width: 100% !important; }
.st-key-cal_nav { margin-left: auto !important; width: fit-content !important; flex: 0 0 auto !important; border: 1px solid #e3e8f0; border-radius: 10px; padding: 0 !important; gap: 0 !important; align-items: center; background: #fff; box-shadow: none; }
.st-key-cal_nav button { font-size: 1.1rem; font-weight: 700; border: none !important; background: transparent !important; min-height: 36px; padding: 0 12px !important; color: #64748b !important; }
.st-key-cal_nav [data-testid="stMarkdownContainer"] p { font-size: .72rem; font-weight: 700; color: #0b1530; margin: 0 !important; padding: 0 14px; line-height: 36px; white-space: nowrap; position: relative; top: -7px; }
.st-key-cal_nav [data-testid="stElementContainer"] { display: flex; align-items: center; }
.st-key-cal_nav button [data-testid="stMarkdownContainer"] p { top: 0 !important; }
.pd-cal { display: grid; grid-template-columns: repeat(7, 1fr); row-gap: 8px; margin-top: 26px; text-align: center; }
.pd-dow { font-size: .6rem; font-weight: 700; color: #7b879c; padding-bottom: 14px; }
.pd-day { height: 44px; display: flex; flex-direction: column; align-items: center; justify-content: center; font-size: .66rem; font-weight: 500; color: #1e293b; margin: 0 14px; border-radius: 10px; gap: 5px; }
.pd-day.dim { color: #c1c9d6; }
.pd-day.today { background: #2563eb; color: #fff; font-weight: 700; box-shadow: 0 6px 14px rgba(37,99,235,.35); }
.pd-day i { width: 4px; height: 4px; border-radius: 50%; display: block; }
.pd-day i.none { background: transparent; }
.dot-present { background: #10b981; } .dot-late { background: #f59e0b; } .dot-absent { background: #ef4444; } .dot-holiday { background: #7c4dff; }
.pd-legend { display: flex; gap: 22px; border-top: 1px solid #edf1f7; margin-top: 18px; padding-top: 18px; font-size: .62rem; color: #7b879c; }
.pd-legend span { display: inline-flex; align-items: center; gap: 7px; }
.pd-legend b { color: #0b1530; margin-left: 4px; }
.pd-legend i { width: 7px; height: 7px; border-radius: 50%; display: inline-block; }

/* ---------- trend ---------- */
.pd-grid2 { display: grid; grid-template-columns: 71fr 29fr; gap: 24px; margin-top: 24px; }
.pd-grid3 { display: grid; grid-template-columns: 43fr 26fr 29fr; gap: 24px; margin-top: 24px; }
.pd-legend2 { display: flex; gap: 18px; font-size: .6rem; color: #7b879c; align-items: center; }
.pd-legend2 span { display: inline-flex; align-items: center; gap: 7px; }
.pd-legend2 i.d { width: 8px; height: 8px; border-radius: 50%; background: #6d5df6; display: inline-block; }
.pd-legend2 i.l { width: 16px; border-top: 1.5px dashed #94a3b8; display: inline-block; }
.pd-trend-svg { width: 100%; height: auto; display: block; margin-top: 8px; }
.pd-metrics { display: grid; grid-template-columns: repeat(4, 1fr); border-top: 1px solid #edf1f7; margin-top: 4px; padding-top: 18px; }
.pd-metric small { display: block; font-size: .54rem; font-weight: 700; letter-spacing: .1em; color: #8b96a8; }
.pd-metric b { font-size: 1.08rem; font-weight: 800; color: #0b1530; letter-spacing: -.01em; }
.pd-metric b em { font-style: normal; font-size: .6rem; font-weight: 700; margin-left: 6px; }
.pd-metric .row { margin-top: 10px; display: flex; align-items: baseline; }
.up { color: #10b981; } .down { color: #ef4444; } .muted { color: #7b879c !important; font-weight: 500 !important; }

/* ---------- leave ---------- */
.pd-leave { display: flex; flex-direction: column; }
.pd-lr { display: flex; align-items: center; gap: 14px; padding: 14px 0; border-bottom: 1px solid #edf1f7; }
.pd-lr:last-of-type { border-bottom: none; }
.pd-lr .pd-ico { width: 40px; height: 40px; background: #f1f4f9; color: #64748b; }
.pd-lr-t { font-size: .76rem; font-weight: 700; color: #0b1530; }
.pd-lr-s { font-size: .62rem; color: #8b96a8; margin-top: 4px; }
.pd-pill { margin-left: auto; font-size: .58rem; font-weight: 700; padding: 5px 10px; border-radius: 999px; display: inline-flex; align-items: center; gap: 6px; }
.pd-pill::before { content: ""; width: 5px; height: 5px; border-radius: 50%; background: currentColor; }
.pill-approved { background: #e3f8ee; color: #0e9f6e; } .pill-pending { background: #fff3dc; color: #d97706; } .pill-rejected { background: #fdecec; color: #dc2626; }
.pd-apply { margin-top: 10px; border: 1.5px dashed #cdd6e6; border-radius: 12px; height: 46px; display: flex; align-items: center; justify-content: center; gap: 10px; font-size: .7rem; font-weight: 700; color: #2748d8; background: #fafcff; }

/* ---------- quick access / announcements / AI ---------- */
.pd-qa { display: grid; grid-template-columns: 1fr 1fr; gap: 14px; margin-top: 22px; }
.pd-qt { display: flex; align-items: center; gap: 16px; border: 1px solid #e8edf5; border-radius: 14px; padding: 18px 18px; height: 82px; }
.pd-qt-t { font-size: .76rem; font-weight: 700; color: #0b1530; flex: 1; }
.pd-qt .go { color: #64748b; display: flex; }
.pd-ann { display: flex; gap: 16px; margin-top: 22px; }
.pd-ann .pd-ico { width: 52px; height: 52px; border-radius: 14px; }
.pd-tag { display: inline-flex; align-items: center; gap: 6px; background: #efeaff; color: #6d4aff; font-size: .52rem; font-weight: 800; letter-spacing: .06em; padding: 5px 10px; border-radius: 999px; }
.pd-tag::before { content: ""; width: 4px; height: 4px; border-radius: 50%; background: currentColor; }
.pd-ann-t { font-size: .84rem; font-weight: 700; color: #0b1530; margin: 12px 0 8px 0; }
.pd-ann-b { font-size: .68rem; line-height: 1.6; color: #7b879c; }
.pd-ann-m { font-size: .6rem; color: #a1abbb; margin-top: 18px; }
.pd-ai { position: relative; overflow: hidden; border-radius: 18px; padding: 24px; color: #fff; display: flex; align-items: center; gap: 22px;
  background: linear-gradient(135deg, #3a3fb8 0%, #5a46d4 55%, #6a4fe0 100%); box-shadow: 0 10px 28px rgba(80,70,200,.28); }
.pd-ai::before { content: ""; position: absolute; left: 14px; top: 76px; width: 72px; height: 72px; border-radius: 50%; background: rgba(255,255,255,.1); }
.pd-ai-ic { position: relative; width: 84px; height: 84px; border-radius: 22px; background: rgba(255,255,255,.18); border: 1px solid rgba(255,255,255,.28); display: flex; align-items: center; justify-content: center; flex-shrink: 0; }
.pd-ai small { display: block; font-size: .52rem; font-weight: 800; letter-spacing: .14em; color: rgba(255,255,255,.75); margin-bottom: 14px; }
.pd .pd-ai-t { font-size: 1.1rem !important; font-weight: 600 !important; line-height: 1.3 !important; letter-spacing: -.02em; color: #fff !important; }
.pd .pd-ai-s { font-size: .6rem !important; line-height: 1.4 !important; color: rgba(255,255,255,.8) !important; margin: 10px 0 16px 0 !important; }
.pd-ai-btn { display: inline-flex; align-items: center; gap: 10px; background: #fff; color: #2f36a8; font-size: .66rem; font-weight: 700; padding: 12px 16px; border-radius: 10px; }
</style>
"""


# ======================================================================================
# Pieces
# ======================================================================================
def _smooth_path(pts):
    """Catmull-Rom -> cubic bezier path through all points."""
    d = f"M {pts[0][0]:.1f} {pts[0][1]:.1f}"
    for i in range(len(pts) - 1):
        p0 = pts[i - 1] if i > 0 else pts[i]
        p1, p2 = pts[i], pts[i + 1]
        p3 = pts[i + 2] if i + 2 < len(pts) else p2
        c1 = (p1[0] + (p2[0] - p0[0]) / 6, p1[1] + (p2[1] - p0[1]) / 6)
        c2 = (p2[0] - (p3[0] - p1[0]) / 6, p2[1] - (p3[1] - p1[1]) / 6)
        d += f" C {c1[0]:.1f} {c1[1]:.1f}, {c2[0]:.1f} {c2[1]:.1f}, {p2[0]:.1f} {p2[1]:.1f}"
    return d


def trend_svg() -> str:
    W, H, x0, x1, top, bot = 1000, 250, 95, 960, 22, 192
    vals, labels = TREND["values"], TREND["labels"]

    def y(v):  # 70..100 -> bottom..top
        return top + (100 - v) / 30 * (bot - top)

    xs = [x0 + i * (x1 - x0) / (len(vals) - 1) for i in range(len(vals))]
    pts = list(zip(xs, [y(v) for v in vals]))
    line = _smooth_path(pts)
    area = f"{line} L {pts[-1][0]:.1f} {bot} L {pts[0][0]:.1f} {bot} Z"
    grid = "".join(
        f'<line x1="{x0}" x2="{x1}" y1="{y(v):.1f}" y2="{y(v):.1f}" stroke="#eef1f7" stroke-width="1"/>'
        f'<text x="{x0 - 38}" y="{y(v) + 4:.1f}" font-size="12" fill="#98a2b3">{v}</text>'
        for v in (100, 90, 80, 70)
    )
    target = (
        f'<line x1="{x0}" x2="{x1}" y1="{y(TREND["target"]):.1f}" y2="{y(TREND["target"]):.1f}" '
        f'stroke="#94a3b8" stroke-width="1.2" stroke-dasharray="5 5"/>'
    )
    dots = "".join(
        f'<circle cx="{px:.1f}" cy="{py:.1f}" r="4.2" fill="#6d5df6" stroke="#fff" stroke-width="2"/>'
        for i, (px, py) in enumerate(pts)
        if i in (0, 1, 2, 3, 4, 5)
    )
    xl = "".join(
        f'<text x="{px:.1f}" y="{H - 8}" font-size="12" fill="#98a2b3" text-anchor="middle">{lb}</text>'
        for (px, _), lb in zip(pts, labels)
    )
    return (
        f'<svg class="pd-trend-svg" viewBox="0 0 {W} {H}" xmlns="http://www.w3.org/2000/svg">'
        f'<defs><linearGradient id="tg" x1="0" y1="0" x2="0" y2="1">'
        f'<stop offset="0" stop-color="#6d5df6" stop-opacity=".22"/><stop offset="1" stop-color="#6d5df6" stop-opacity=".02"/>'
        f'</linearGradient></defs>{grid}{target}'
        f'<path d="{area}" fill="url(#tg)"/><path d="{line}" fill="none" stroke="#6d5df6" stroke-width="2.4" stroke-linecap="round"/>'
        f'{dots}{xl}</svg>'
    )


def header_and_stats(now: datetime, name: str, checkin: datetime | None) -> str:
    hour = now.hour
    greet = "Good morning" if hour < 12 else "Good afternoon" if hour < 17 else "Good evening"
    att_val, att_note = ("Present", f"Checked in at {checkin:%I:%M %p}") if checkin else ("Not yet", "You haven't checked in today")
    pct = LEAVE_BALANCE["remaining"] / LEAVE_BALANCE["total"] * 100
    return _compact(f"""
    <div class="pd">
    <div class="pd-top">
    <div>
    <div class="pd-eyebrow">EMPLOYEE DASHBOARD</div>
    <h1 class="pd-hello">{greet}, {html_lib.escape(name)}! 👋</h1>
    <p class="pd-hello-sub">Here's what's happening with your HR today.</p>
    </div>
    <div class="pd-date">
    <div class="pd-datebox"><b>{now.day}</b><span>{now:%b}</span></div>
    <div><div class="pd-date-main">{now:%A, %B} {now.day}</div><div class="pd-date-sub">{now:%I:%M %p} · {WEATHER}</div></div>
    </div>
    </div>
    <div class="pd-stats">
    <div class="pd-card pd-stat go go-attendance"><div class="pd-ico c-green" style="width:52px;height:52px">{icon("check", 24)}</div>
    <div class="pd-stat-body"><div class="pd-stat-label">ATTENDANCE</div><div class="pd-stat-value">{att_val}</div><div class="pd-stat-note">{att_note}</div></div>
    <div class="pd-stat-go">{icon("chev", 16)}</div></div>
    <div class="pd-card pd-stat go go-leave"><div class="pd-ico c-purple">{icon("send", 24)}</div>
    <div class="pd-stat-body"><div class="pd-stat-label">LEAVE BALANCE</div><div class="pd-stat-value">{LEAVE_BALANCE["remaining"]} Days</div><div class="pd-stat-note">of {LEAVE_BALANCE["total"]} days remaining</div></div>
    <div class="pd-stat-go">{icon("chev", 16)}</div><div class="pd-bar" style="width:{pct:.0f}%"></div></div>
    <div class="pd-card pd-stat go go-holidays"><div class="pd-ico c-amber">{icon("calendar", 24)}</div>
    <div class="pd-stat-body"><div class="pd-stat-label">NEXT HOLIDAY</div><div class="pd-stat-value">{NEXT_HOLIDAY["date"]}</div><div class="pd-stat-note">{NEXT_HOLIDAY["name"]} · In {NEXT_HOLIDAY["in_days"]} days</div></div>
    <div class="pd-stat-go">{icon("chev", 16)}</div></div>
    <div class="pd-card pd-stat go go-payroll"><div class="pd-ico c-blue">{icon("file", 24)}</div>
    <div class="pd-stat-body"><div class="pd-stat-label">MY PAYSLIP</div><div class="pd-stat-value">{PAYSLIP["period"]}</div><div class="pd-stat-note">{PAYSLIP["note"]}</div></div>
    <div class="pd-stat-go">{icon("chev", 16)}</div></div>
    </div>
    </div>
    """)


def attendance_card(now: datetime):
    checkin = st.session_state.get("checked_in")
    checkout = st.session_state.get("checked_out")
    working = checkin is not None and checkout is None
    state = "in" if working else "done" if checkout else "notin"

    with st.container(key=f"pc_att_{state}"):
        if checkin:
            end = checkout or now
            hrs = max((end - checkin).total_seconds() / 3600, 0)
            pct = min(hrs / SHIFT["hours"] * 100, 100)
            status_chip = "Checked in" if working else "Shift completed"
            wk_label = "In progress" if working else "Completed"
            wk_note = "Shift tracking active" if working else f"Total {hrs:.1f} hrs worked"
            in_val, in_note = f"{checkin:%I:%M %p}", "Recorded"
            out_val, out_note = (f"{checkout:%I:%M %p}", "Recorded") if checkout else ("— —", "Pending")
        else:
            pct, status_chip, wk_label, wk_note = 0, "Not checked in", "Not started", "Check in to start tracking"
            in_val, in_note, out_val, out_note = "— —", "Not yet", "— —", "Pending"

        st.markdown(_compact(f"""
        <div class="pd">
        <div class="pd-att-head"><div><div class="pd-att-title">TODAY'S ATTENDANCE</div><div class="pd-att-date">{now:%A, %b} {now.day}</div></div>
        <span class="pd-chip">{status_chip}</span></div>
        <div class="pd-shift"><div class="pd-shift-l">{icon("clock", 16)} {SHIFT["name"]}</div><span class="pd-chip">{SHIFT["place"]}</span></div>
        <div class="pd-time"><small>CURRENT TIME</small><b>{now:%I:%M %p}</b></div>
        <div class="pd-io">
        <div class="pd-iob"><small>CHECK IN</small><b>{in_val}</b><span>{in_note}</span></div>
        <div class="pd-iob"><small>CHECK OUT</small><b>{out_val}</b><span>{out_note}</span></div>
        </div>
        </div>
        """), unsafe_allow_html=True)

        if not checkin:
            st.button("Check In Now  →", key="btn_checkin", use_container_width=True,
                      on_click=lambda: st.session_state.update(checked_in=datetime.now(), checked_out=None))
        elif working:
            st.button("Check Out Now  ←", key="btn_checkout", use_container_width=True,
                      on_click=lambda: st.session_state.update(checked_out=datetime.now()))
        else:
            st.button("Start new shift", key="btn_checkout", use_container_width=True,
                      on_click=lambda: st.session_state.update(checked_in=None, checked_out=None))

        st.markdown(_compact(f"""
        <div class="pd"><div class="pd-work">
        <div class="pd-work-top"><span>{icon("clock", 14)} Working hours</span><span>{wk_label}</span></div>
        <div class="pd-track"><i style="width:{pct:.0f}%"></i></div><small>{wk_note}</small>
        </div></div>
        """), unsafe_allow_html=True)


def calendar_card(today: date):
    st.session_state.setdefault("cal_offset", 0)
    idx = today.year * 12 + today.month - 1 + st.session_state.cal_offset
    year, month = divmod(idx, 12)
    month += 1
    statuses = get_month_statuses(year, month, today)
    counts = {k: sum(1 for v in statuses.values() if v == k) for k in ("present", "late", "absent", "holiday")}

    cells = "".join(f'<div class="pd-dow">{d}</div>' for d in ("Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"))
    cal = calendar.Calendar(firstweekday=6)
    for dt in cal.itermonthdates(year, month):
        if dt.month != month:
            cells += f'<div class="pd-day dim">{dt.day}<i class="none"></i></div>'
            continue
        st_ = statuses.get(dt.day)
        dot = f'<i class="dot-{st_}"></i>' if st_ else '<i class="none"></i>'
        cls = "pd-day today" if dt == today else "pd-day"
        cells += f'<div class="{cls}">{dt.day}{dot}</div>'

    with st.container(key="pc_cal"):
        with st.container(horizontal=True, key="cal_head", horizontal_alignment="distribute"):
            st.markdown(_compact("""
            <div class="pd"><h3 class="pd-ctitle">Attendance overview</h3><p class="pd-csub">Your activity this month</p></div>
            """), unsafe_allow_html=True)
            with st.container(horizontal=True, key="cal_nav", vertical_alignment="center"):
                st.button("‹", key="cal_prev",
                          on_click=lambda: st.session_state.update(cal_offset=st.session_state.cal_offset - 1))
                st.markdown(f"{calendar.month_name[month]} {year}")
                st.button("›", key="cal_next",
                          on_click=lambda: st.session_state.update(cal_offset=st.session_state.cal_offset + 1))
        st.markdown(_compact(f"""
        <div class="pd"><div class="pd-cal">{cells}</div>
        <div class="pd-legend">
        <span><i style="background:#10b981"></i>Present <b>{counts["present"]}</b></span>
        <span><i style="background:#f59e0b"></i>Late <b>{counts["late"]}</b></span>
        <span><i style="background:#ef4444"></i>Absent <b>{counts["absent"]}</b></span>
        <span><i style="background:#7c4dff"></i>Holiday <b>{counts["holiday"]}</b></span>
        </div></div>
        """), unsafe_allow_html=True)


def lower_sections() -> str:
    leave_rows = "".join(
        f'<div class="pd-lr go go-leave"><div class="pd-ico">{icon(r["icon"], 18)}</div>'
        f'<div><div class="pd-lr-t">{r["title"]}</div><div class="pd-lr-s">{r["when"]}</div></div>'
        f'<span class="pd-pill pill-{r["status"].lower()}">{r["status"]}</span></div>'
        for r in get_leave_requests()
    )
    quick = [("Apply Leave", "calendar", "c-purple", "leave"), ("View Payslip", "file", "c-blue", "payroll"),
             ("Update Profile", "user", "c-teal", "cv"), ("My Skills & CV", "award", "c-amber", "cv")]
    quick_html = "".join(
        f'<div class="pd-qt go go-{g}"><div class="pd-ico {c}">{icon(i, 20)}</div><div class="pd-qt-t">{t}</div>'
        f'<span class="go">{icon("chev", 16)}</span></div>'
        for t, i, c, g in quick
    )
    T = TREND
    return _compact(f"""
    <div class="pd">
    <div class="pd-grid2">
    <div class="pd-card">
    <div class="pd-head"><div><h3 class="pd-ctitle">Attendance trend</h3><p class="pd-csub">Monthly attendance rate vs {T["target"]}% target</p></div>
    <div class="pd-legend2"><span><i class="d"></i>Attendance %</span><span><i class="l"></i>Target {T["target"]}%</span></div></div>
    {trend_svg()}
    <div class="pd-metrics">
    <div class="pd-metric"><small>AVG. RATE</small><div class="row"><b>{T["avg"]}<em class="up">{T["avg_delta"]}</em></b></div></div>
    <div class="pd-metric"><small>BEST MONTH</small><div class="row"><b>{T["best_month"]}<em class="up">{T["best_value"]}</em></b></div></div>
    <div class="pd-metric"><small>CURRENT STREAK</small><div class="row"><b>{T["streak"]}<em class="muted">On time</em></b></div></div>
    <div class="pd-metric"><small>VS TARGET</small><div class="row"><b class="down">{T["vs_target"]}<em class="muted">Below {T["target"]}%</em></b></div></div>
    </div></div>
    <div class="pd-card pd-leave">
    <div class="pd-head"><div><h3 class="pd-ctitle">Leave requests</h3><p class="pd-csub">Recent applications</p></div><span class="pd-link go go-leave">View all {icon("chev", 14)}</span></div>
    <div style="margin-top:22px">{leave_rows}</div>
    <div class="pd-apply go go-leave">{icon("plus", 16)} Apply for leave</div>
    </div>
    </div>
    <div class="pd-grid3">
    <div class="pd-card"><h3 class="pd-ctitle">Quick access</h3><p class="pd-csub">Frequently used services</p><div class="pd-qa">{quick_html}</div></div>
    <div class="pd-card">
    <div class="pd-head"><div><h3 class="pd-ctitle">Announcements</h3><p class="pd-csub">Latest from PeopleHub</p></div><span class="pd-link go go-announcements">View all {icon("chev", 14)}</span></div>
    <div class="pd-ann go go-announcements"><div class="pd-ico c-purple">{icon("megaphone", 22)}</div>
    <div><span class="pd-tag">{ANNOUNCEMENT["tag"]}</span><div class="pd-ann-t">{ANNOUNCEMENT["title"]}</div>
    <div class="pd-ann-b">{ANNOUNCEMENT["body"]}</div><div class="pd-ann-m">{ANNOUNCEMENT["meta"]}</div></div></div>
    </div>
    <div class="pd-ai go go-ai"><div class="pd-ai-ic">{icon("sparkles", 40, "#fff", 1.6)}</div>
    <div><small>PEOPLEHUB AI</small><h3 class="pd-ai-t">Your HR questions, answered instantly.</h3>
    <p class="pd-ai-s">Get help with policies, leave, payroll and more.</p>
    <span class="pd-ai-btn go go-ai">Start a conversation {icon("chev", 14)}</span></div></div>
    </div>
    </div>
    """)


# ======================================================================================
# Entry point
# ======================================================================================
def render_dashboard():
    now = datetime.now()
    name = st.session_state.get("employee_name", "John")
    checkin = st.session_state.get("checked_in")

    st.markdown(CSS, unsafe_allow_html=True)
    st.markdown(header_and_stats(now, name, checkin), unsafe_allow_html=True)

    st.markdown('<div style="height:0"></div>', unsafe_allow_html=True)
    left, right = st.columns([43, 57], gap="medium")
    with left:
        attendance_card(now)
    with right:
        calendar_card(now.date())

    st.markdown(lower_sections(), unsafe_allow_html=True)


# Alias so the app router can import it under the name it already uses.
render_employee_dashboard = render_dashboard
