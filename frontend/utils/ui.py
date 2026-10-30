"""
Shared UI helpers for the PeopleHub employee pages.

Everything the pages have in common lives here: icons, base CSS (cards, stat tiles, tables,
pills, buttons, month switcher), the demo-state defaults, and small HTML builders.
"""
import calendar
import html as html_lib
from contextlib import contextmanager
from datetime import date, datetime

import streamlit as st

esc = html_lib.escape

# ======================================================================================
# Icons (lucide-style)
# ======================================================================================
ICONS = {
    "check": '<polyline points="20 6 9 17 4 12"/>',
    "x": '<path d="M18 6 6 18M6 6l12 12"/>',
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
    "download": '<path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><path d="m7 10 5 5 5-5M12 15V3"/>',
    "lock": '<rect x="4" y="11" width="16" height="10" rx="2"/><path d="M8 11V7a4 4 0 0 1 8 0v4"/>',
    "wallet": '<path d="M20 12V8H6a2 2 0 0 1 0-4h12v4"/><path d="M4 6v12a2 2 0 0 0 2 2h14v-4"/><path d="M18 12a2 2 0 0 0 0 4h4v-4z"/>',
}


def icon(name: str, size: int = 20, color: str = "currentColor", sw: float = 1.8) -> str:
    return (
        f'<svg width="{size}" height="{size}" viewBox="0 0 24 24" fill="none" stroke="{color}" '
        f'stroke-width="{sw}" stroke-linecap="round" stroke-linejoin="round">{ICONS[name]}</svg>'
    )


def compact(s: str) -> str:
    """Strip indentation / blank lines so Markdown never turns HTML into a code block."""
    return "\n".join(line.strip() for line in s.splitlines() if line.strip())


# ======================================================================================
# Demo state (shared across pages - same keys the dashboard uses)
# ======================================================================================
def ensure_state() -> None:
    defaults = {
        "checked_in": None,
        "checked_out": None,
        "leave_requests": [
            {"Leave Type": "Annual Leave", "Date Range": "Apr 24 – Apr 26", "Duration": "3 days",
             "Reason": "Family vacation", "Status": "Approved"},
            {"Leave Type": "Work from Home", "Date Range": "May 2, 2025", "Duration": "1 day",
             "Reason": "Home appointment", "Status": "Pending"},
            {"Leave Type": "Sick Leave", "Date Range": "Mar 18, 2025", "Duration": "1 day",
             "Reason": "Medical rest", "Status": "Approved"},
        ],
        "profile": {"name": "John Carter", "title": "Senior Product Designer", "dept": "Product & Design",
                    "years": "7+ years", "emp_id": "PH-2048"},
        "summary": ("Product designer focused on turning complex workflows into intuitive experiences. "
                    "I partner closely with product and engineering teams to build thoughtful, scalable "
                    "products that people enjoy using."),
        "skills": ["Product Design", "User Research", "Design Systems", "Figma",
                   "Prototyping", "Data Analysis", "Agile", "Mentoring"],
        "experience": [{"title": "Senior Product Designer", "company": "PeopleHub · Full-time",
                        "period": "Aug 2021 – Present · 3 yrs 8 mos"}],
        "chat": [],
        "chat_open": False,
    }
    for k, v in defaults.items():
        st.session_state.setdefault(k, v)
    _sync_shared()


def _sync_shared() -> None:
    """Pull what HR changed in the shared store: leave decisions and the holiday calendar."""
    from utils import store  # local import: store is optional for the employee pages

    for r in st.session_state.get("leave_requests", []):
        rid = r.get("_rid")
        if rid is not None:
            status = store.leave_status(rid)
            if status:
                r["Status"] = status
    HOLIDAYS.clear()
    HOLIDAYS.update(store.holidays_for(date.today().year))


def go_to(page: str) -> None:
    """Navigate (the app router reads st.session_state.current_page)."""
    st.session_state.current_page = page


# ======================================================================================
# Base CSS
# ======================================================================================
BASE_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Manrope:wght@400;500;600;700;800&display=swap');
.stApp { background: #f6f8fc !important; }
.block-container, [data-testid="stMainBlockContainer"] { padding: 28px 36px 64px 36px !important; max-width: 100% !important; }
.u, .u *, [class*="st-key-uc_"] *, [class*="st-key-ub"] button, [class*="st-key-mnav_"] * { font-family: 'Manrope', -apple-system, 'Segoe UI', sans-serif; }
.u * { box-sizing: border-box; }
.u h1, .u h2, .u h3, .u p { margin: 0 !important; padding: 0 !important; }
[data-testid="stVerticalBlock"] { gap: 24px; }
[data-testid="stHorizontalBlock"] { gap: 24px !important; }

/* ---- page header ---- */
[class*="st-key-uhead_"] { justify-content: space-between !important; width: 100% !important; align-items: flex-start !important; gap: 16px !important; margin-bottom: 12px; }
.u .u-title { font-size: 2.1rem !important; font-weight: 700 !important; letter-spacing: -.035em; color: #0b1530 !important; line-height: 1.15 !important; }
.u .u-sub { font-size: .88rem !important; color: #6b7a90 !important; margin-top: 10px !important; line-height: 1.4 !important; }

/* ---- cards ---- */
.u-card, [class*="st-key-uc_"] { background: #fff; border: 1px solid #e8edf5; border-radius: 18px; box-shadow: 0 1px 3px rgba(15,23,42,.04); }
.u-card, [class*="st-key-uc_"] { padding: 24px; }
[class*="st-key-uc_"] [data-testid="stVerticalBlock"] { gap: 0 !important; }
[class*="st-key-uchead_"] [data-testid="stSelectbox"], [class*="st-key-uchead_"] [data-testid="stTextInput"] { flex: 0 0 auto !important; }
[class*="st-key-uchead_"] { justify-content: space-between !important; width: 100% !important; align-items: flex-start !important; gap: 12px !important; }
.u .u-ct { font-size: 1.02rem !important; font-weight: 700 !important; color: #0b1530 !important; letter-spacing: -.01em; line-height: 1.3 !important; }
.u .u-cs { font-size: .7rem !important; color: #7b879c !important; margin-top: 5px !important; }
.u-link { font-size: .7rem; font-weight: 700; color: #2748d8; display: inline-flex; align-items: center; gap: 6px; }

/* ---- icon tiles ---- */
.u-ico { width: 52px; height: 52px; border-radius: 14px; display: flex; align-items: center; justify-content: center; flex-shrink: 0; }
.c-purple { background: #f0eaff; color: #7c4dff; } .c-blue { background: #e8f0ff; color: #2563eb; }
.c-teal { background: #dff7f5; color: #0fa89c; } .c-amber { background: #fff3dc; color: #f59e0b; }
.c-green { background: #e3f8ee; color: #10b981; } .c-red { background: #fdecec; color: #ef4444; }
.c-gray { background: #f1f4f9; color: #64748b; }

/* ---- stat tiles ---- */
.u-stats { display: grid; grid-template-columns: repeat(4, 1fr); gap: 24px; }
.u-stat { display: flex; align-items: center; gap: 18px; padding: 22px 24px; }
.u-stat small { display: block; font-size: .72rem; color: #7b879c; font-weight: 500; }
.u-stat b { display: block; font-size: 1.55rem; font-weight: 800; color: #0b1530; letter-spacing: -.02em; margin: 5px 0 3px 0; line-height: 1.1; }
.u-stat span { font-size: .64rem; color: #8b96a8; }

/* ---- pills ---- */
.u-pill { display: inline-flex; align-items: center; gap: 6px; font-size: .58rem; font-weight: 700; padding: 5px 10px; border-radius: 999px; white-space: nowrap; }
.u-pill::before { content: ""; width: 5px; height: 5px; border-radius: 50%; background: currentColor; }
.p-ok { background: #e3f8ee; color: #0e9f6e; } .p-warn { background: #fff3dc; color: #d97706; }
.p-bad { background: #fdecec; color: #dc2626; } .p-info { background: #efeaff; color: #6d4aff; } .p-blue { background: #e8f0ff; color: #2563eb; }

/* ---- tables ---- */
.u-table { width: 100%; border-collapse: separate; border-spacing: 0; margin-top: 20px; }
.u-table th { background: #f6f8fc; font-size: .62rem; font-weight: 700; color: #6b7a90; text-align: left; padding: 13px 16px; letter-spacing: .02em; }
.u-table th:first-child { border-radius: 10px 0 0 10px; } .u-table th:last-child { border-radius: 0 10px 10px 0; }
.u-table td { padding: 19px 16px; font-size: .72rem; color: #1e293b; border-bottom: 1px solid #edf1f7; }
.u-table tr:last-child td { border-bottom: none !important; }
.u .u-table, .u .u-table th, .u .u-table td { border-left: none !important; border-right: none !important; border-top: none !important; }
.u .u-table td { border-bottom: 1px solid #edf1f7 !important; }
.u .u-table th { border-bottom: none !important; }
.u-empty { text-align: center; padding: 36px 0 14px 0; font-size: .78rem; color: #8b96a8; }

/* ---- buttons (by key prefix) ---- */
[class*="st-key-ubp_"] button, [class*="st-key-ubp_"] a { background: #2563eb !important; color: #fff !important; border: none !important; border-radius: 10px !important; min-height: 46px; padding: 0 20px !important; box-shadow: 0 8px 18px rgba(37,99,235,.28); }
[class*="st-key-ubg_"] button, [class*="st-key-ubg_"] a { background: #fff !important; color: #0b1530 !important; border: 1px solid #e3e8f0 !important; border-radius: 10px !important; min-height: 46px; padding: 0 20px !important; box-shadow: none; }
[class*="st-key-ubl_"] button { background: transparent !important; border: none !important; color: #2748d8 !important; min-height: 28px; padding: 0 4px !important; box-shadow: none; }
[class*="st-key-ubp_"] button p, [class*="st-key-ubg_"] button p { font-size: .82rem !important; font-weight: 700 !important; }
[class*="st-key-ubl_"] button p { font-size: .72rem !important; font-weight: 700 !important; }
[class*="st-key-ubp_"] button p { color: #fff !important; }

/* ---- month switcher ---- */
[class*="st-key-mnav_"] { margin-left: auto !important; width: fit-content !important; flex: 0 0 auto !important; border: 1px solid #e3e8f0; border-radius: 10px; padding: 0 !important; gap: 0 !important; align-items: center; background: #fff; }
[class*="st-key-mnav_"] button { font-size: 1.1rem; font-weight: 700; border: none !important; background: transparent !important; min-height: 36px; padding: 0 12px !important; color: #64748b !important; }
[class*="st-key-mnav_"] [data-testid="stMarkdownContainer"] p { font-size: .72rem; font-weight: 700; color: #0b1530; margin: 0 !important; padding: 0 14px; line-height: 36px; white-space: nowrap; position: relative; top: -7px; }
[class*="st-key-mnav_"] [data-testid="stElementContainer"] { display: flex; align-items: center; }
[class*="st-key-mnav_"] button [data-testid="stMarkdownContainer"] p { top: 0 !important; }

/* ---- trend chart ---- */
.u-legend2 { display: flex; gap: 18px; font-size: .6rem; color: #7b879c; align-items: center; }
.u-legend2 span { display: inline-flex; align-items: center; gap: 7px; }
.u-legend2 i.d { width: 8px; height: 8px; border-radius: 50%; background: #6d5df6; display: inline-block; }
.u-legend2 i.l { width: 16px; border-top: 1.5px dashed #94a3b8; display: inline-block; }
.u-trend-svg { width: 100%; height: auto; display: block; margin-top: 8px; }
.u-metrics { display: grid; grid-template-columns: repeat(4, 1fr); border-top: 1px solid #edf1f7; margin-top: 6px; padding-top: 18px; }
.u-metric small { display: block; font-size: .54rem; font-weight: 700; letter-spacing: .1em; color: #8b96a8; }
.u-metric b { font-size: 1.08rem; font-weight: 800; color: #0b1530; letter-spacing: -.01em; }
.u-metric b em { font-style: normal; font-size: .6rem; font-weight: 700; margin-left: 6px; }
.u-metric .row { margin-top: 10px; display: flex; align-items: baseline; }
.up { color: #10b981; } .down { color: #ef4444 !important; } .muted { color: #7b879c !important; font-weight: 500 !important; }

/* ---- legend dots ---- */
.u-legend { display: flex; gap: 22px; border-top: 1px solid #edf1f7; margin-top: 20px; padding-top: 18px; font-size: .62rem; color: #7b879c; }
.u-legend span { display: inline-flex; align-items: center; gap: 7px; }
.u-legend i { width: 7px; height: 7px; border-radius: 50%; display: inline-block; }
.dot-present { background: #10b981; } .dot-late { background: #f59e0b; } .dot-absent { background: #ef4444; } .dot-holiday { background: #7c4dff; }

/* ---- dialogs ---- */
[data-testid="stDialog"] [data-testid="stVerticalBlock"] { gap: 14px; }
</style>
"""


def inject_css(extra: str = "") -> None:
    st.markdown(compact(BASE_CSS) + "\n" + (compact(extra) if extra else ""), unsafe_allow_html=True)


# ======================================================================================
# Small builders
# ======================================================================================
PILL_CLASS = {
    "approved": "p-ok", "paid": "p-ok", "present": "p-ok", "active": "p-ok",
    "pending": "p-warn", "late": "p-warn",
    "rejected": "p-bad", "absent": "p-bad", "cancelled": "p-bad",
}


def pill(status: str) -> str:
    return f'<span class="u-pill {PILL_CLASS.get(status.lower(), "p-info")}">{esc(status)}</span>'


@contextmanager
def page_head(title: str, subtitle: str):
    """Page title on the left; whatever you create inside the `with` block lands on the right."""
    slug = "".join(c for c in title.lower() if c.isalnum())
    with st.container(horizontal=True, key=f"uhead_{slug}", vertical_alignment="top"):
        st.markdown(compact(
            f'<div class="u"><h1 class="u-title">{esc(title)}</h1><p class="u-sub">{esc(subtitle)}</p></div>'
        ), unsafe_allow_html=True)
        yield


def card_title(title: str, subtitle: str = "") -> str:
    sub = f'<p class="u-cs">{esc(subtitle)}</p>' if subtitle else ""
    return f'<div class="u"><h3 class="u-ct">{esc(title)}</h3>{sub}</div>'


def stat_cards(items) -> str:
    """items: (label, value, note, icon_name, tone)."""
    cells = "".join(
        f'<div class="u-card u-stat"><div class="u-ico c-{tone}">{icon(ic, 24)}</div>'
        f'<div><small>{esc(label)}</small><b>{esc(str(value))}</b><span>{esc(note)}</span></div></div>'
        for label, value, note, ic, tone in items
    )
    return compact(f'<div class="u"><div class="u-stats">{cells}</div></div>')


def month_switcher(key: str, base: date):
    """Prev/next month pill. Returns (year, month). Call inside a horizontal header container."""
    st.session_state.setdefault(f"{key}_off", 0)
    idx = base.year * 12 + base.month - 1 + st.session_state[f"{key}_off"]
    year, month = divmod(idx, 12)
    month += 1
    with st.container(horizontal=True, key=f"mnav_{key}", vertical_alignment="center"):
        st.button("‹", key=f"{key}_prev",
                  on_click=lambda: st.session_state.update({f"{key}_off": st.session_state[f"{key}_off"] - 1}))
        st.markdown(f"{calendar.month_name[month]} {year}")
        st.button("›", key=f"{key}_next",
                  on_click=lambda: st.session_state.update({f"{key}_off": st.session_state[f"{key}_off"] + 1}))
    return year, month


# ---- shared demo data ---------------------------------------------------------------
HOLIDAYS = {  # (month, day) -> (name, type)
    (1, 1): ("New Year's Day", "Public Holiday"),
    (5, 1): ("Labor Day", "Public Holiday"),
    (5, 26): ("Memorial Day", "National Holiday"),
    (7, 4): ("Independence Day", "National Holiday"),
    (9, 1): ("Labor Day", "Public Holiday"),
    (12, 25): ("Christmas Day", "Public Holiday"),
}


def month_statuses(year: int, month: int, today: date) -> dict:
    """day -> 'present' | 'late' | 'absent' | 'holiday'. Demo logic - replace with real data."""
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


# ---- trend chart (smooth area chart as SVG) -------------------------------------------
TREND = {
    "labels": ["Nov", "Dec", "Jan", "Feb", "Mar", "Apr"], "values": [77.5, 84.5, 80.5, 92.5, 91.0, 95.5],
    "target": 95, "avg": "89.6%", "avg_delta": "+2.3%", "best_month": "April", "best_value": "96%",
    "streak": "12 days", "vs_target": "-5.4%",
}


def _smooth_path(pts):
    d = f"M {pts[0][0]:.1f} {pts[0][1]:.1f}"
    for i in range(len(pts) - 1):
        p0 = pts[i - 1] if i > 0 else pts[i]
        p1, p2 = pts[i], pts[i + 1]
        p3 = pts[i + 2] if i + 2 < len(pts) else p2
        c1 = (p1[0] + (p2[0] - p0[0]) / 6, p1[1] + (p2[1] - p0[1]) / 6)
        c2 = (p2[0] - (p3[0] - p1[0]) / 6, p2[1] - (p3[1] - p1[1]) / 6)
        d += f" C {c1[0]:.1f} {c1[1]:.1f}, {c2[0]:.1f} {c2[1]:.1f}, {p2[0]:.1f} {p2[1]:.1f}"
    return d


def trend_svg(width: int = 1000, height: int = 250) -> str:
    W, H, x0, x1, top, bot = width, height, 95, width - 40, 22, height - 58
    vals, labels = TREND["values"], TREND["labels"]
    y = lambda v: top + (100 - v) / 30 * (bot - top)  # noqa: E731
    xs = [x0 + i * (x1 - x0) / (len(vals) - 1) for i in range(len(vals))]
    pts = list(zip(xs, [y(v) for v in vals]))
    line = _smooth_path(pts)
    area = f"{line} L {pts[-1][0]:.1f} {bot} L {pts[0][0]:.1f} {bot} Z"
    grid = "".join(
        f'<line x1="{x0}" x2="{x1}" y1="{y(v):.1f}" y2="{y(v):.1f}" stroke="#eef1f7"/>'
        f'<text x="{x0 - 38}" y="{y(v) + 4:.1f}" font-size="12" fill="#98a2b3">{v}</text>' for v in (100, 90, 80, 70))
    ty = y(TREND["target"])
    target = f'<line x1="{x0}" x2="{x1}" y1="{ty:.1f}" y2="{ty:.1f}" stroke="#94a3b8" stroke-width="1.2" stroke-dasharray="5 5"/>'
    dots = "".join(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="4.2" fill="#6d5df6" stroke="#fff" stroke-width="2"/>' for px, py in pts)
    xl = "".join(f'<text x="{px:.1f}" y="{H - 8}" font-size="12" fill="#98a2b3" text-anchor="middle">{lb}</text>'
                 for (px, _), lb in zip(pts, labels))
    return (
        f'<svg class="u-trend-svg" viewBox="0 0 {W} {H}" xmlns="http://www.w3.org/2000/svg"><defs>'
        f'<linearGradient id="utg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#6d5df6" stop-opacity=".22"/>'
        f'<stop offset="1" stop-color="#6d5df6" stop-opacity=".02"/></linearGradient></defs>{grid}{target}'
        f'<path d="{area}" fill="url(#utg)"/><path d="{line}" fill="none" stroke="#6d5df6" stroke-width="2.4" stroke-linecap="round"/>'
        f'{dots}{xl}</svg>'
    )


def trend_card() -> str:
    T = TREND
    return compact(f"""
    <div class="u"><div class="u-card">
    <div style="display:flex;justify-content:space-between;align-items:flex-start">
    <div><h3 class="u-ct">Attendance trend</h3><p class="u-cs">Monthly attendance rate vs {T["target"]}% target</p></div>
    <div class="u-legend2"><span><i class="d"></i>Attendance %</span><span><i class="l"></i>Target {T["target"]}%</span></div></div>
    {trend_svg(1450, 290)}
    <div class="u-metrics">
    <div class="u-metric"><small>AVG. RATE</small><div class="row"><b>{T["avg"]}<em class="up">{T["avg_delta"]}</em></b></div></div>
    <div class="u-metric"><small>BEST MONTH</small><div class="row"><b>{T["best_month"]}<em class="up">{T["best_value"]}</em></b></div></div>
    <div class="u-metric"><small>CURRENT STREAK</small><div class="row"><b>{T["streak"]}<em class="muted">On time</em></b></div></div>
    <div class="u-metric"><small>VS TARGET</small><div class="row"><b class="down">{T["vs_target"]}<em class="muted">Below {T["target"]}%</em></b></div></div>
    </div></div></div>
    """)


def table(headers, rows) -> str:
    """rows: list of lists of ready-made HTML cell strings."""
    th = "".join(f"<th>{esc(h)}</th>" for h in headers)
    if not rows:
        return '<div class="u"><div class="u-empty">No records found.</div></div>'
    body = "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in rows)
    return compact(f'<div class="u"><table class="u-table"><thead><tr>{th}</tr></thead><tbody>{body}</tbody></table></div>')
