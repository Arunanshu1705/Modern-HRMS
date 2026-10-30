"""
App shell for the employee portal: dark sidebar (navigation, help card, footer) and the
fixed top bar (help, notifications, user menu).

    from utils.layout import render_shell
    render_shell(active_page)   # call before rendering the page content

Navigation sets st.session_state.current_page; app.py reads it to pick the page.
"""

import urllib.parse
import streamlit as st
import streamlit.components.v1 as components

from utils.ui import ICONS, compact, esc, go_to

NAV = [  # (page name, key slug, icon)
    ("Dashboard", "dashboard", "grid"),
    ("Attendance", "attendance", "clock"),
    ("Leave", "leave", "calendar"),
    ("Payroll", "payroll", "wallet"),
    ("CV & Skills", "cv", "user"),
    ("Announcements", "announcements", "megaphone"),
    ("Holidays", "holidays", "calendar"),
    ("AI Assistant", "ai", "sparkles"),
]

NOTIFS = [  # title, sub, when, icon, bg, fg, target page slug, unread
    ("Leave request approved", "Your Casual Leave for Apr 24–25 was approved", "2 hours ago", "calendar", "#e6f8ef", "#059669", "leave", True),
    ("April payslip is ready", "Your payslip has been generated", "Yesterday", "wallet", "#e8f1ff", "#2563eb", "payroll", True),
    ("Company townhall on Friday", "New announcement from HR", "2 days ago", "megaphone", "#f1eaff", "#7c3aed", "announcements", False),
    ("Upcoming holiday: Labor Day", "Office closed on May 1", "3 days ago", "calendar", "#fff4dd", "#d97706", "holidays", False),
]
HELP_ITEMS = [  # title, sub, icon, bg, fg, target
    ("Ask the AI Assistant", "Instant answers about HR and policies", "sparkles", "#f1eaff", "#7c3aed", "ai"),
    ("Leave & attendance help", "Apply for leave or check your records", "clock", "#e6f8ef", "#059669", "leave"),
    ("Payroll questions", "Find payslips and tax statements", "wallet", "#e8f1ff", "#2563eb", "payroll"),
]

SHELL_ICONS = dict(ICONS)
SHELL_ICONS.update({
    "grid": '<rect x="3" y="3" width="7" height="7" rx="1.5"/><rect x="14" y="3" width="7" height="7" rx="1.5"/>'
            '<rect x="3" y="14" width="7" height="7" rx="1.5"/><rect x="14" y="14" width="7" height="7" rx="1.5"/>',
    "help": '<circle cx="12" cy="12" r="10"/><path d="M9.1 9a3 3 0 0 1 5.8 1c0 2-3 3-3 3M12 17h.01"/>',
    "bell": '<path d="M6 8a6 6 0 0 1 12 0c0 7 3 9 3 9H3s3-2 3-9"/><path d="M10.3 21a1.94 1.94 0 0 0 3.4 0"/>',
    "logout": '<path d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4M16 17l5-5-5-5M21 12H9"/>',
    "menu": '<path d="M4 6h16M4 12h16M4 18h10"/>',
    "chevd": '<path d="m6 9 6 6 6-6"/>',
    "chevl": '<path d="m15 18-6-6 6-6"/>',
})


def _svg(name: str, size: int = 22, color: str = "currentColor", sw: float = 1.7) -> str:
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" viewBox="0 0 24 24" fill="none" '
            f'stroke="{color}" stroke-width="{sw}" stroke-linecap="round" stroke-linejoin="round">{SHELL_ICONS[name]}</svg>')


def _data_uri(name: str, color: str) -> str:
    return "data:image/svg+xml;utf8," + urllib.parse.quote(_svg(name, 22, color), safe="/:=;,")


def _nav_css() -> str:
    rules = []
    for _, slug, ic in NAV:
        off, on = _data_uri(ic, "#aebfdc"), _data_uri(ic, "#ffffff")
        rules.append(f'.st-key-nav_{slug} button::before {{ background-image: url("{off}"); }}')
        rules.append(f'.st-key-nav_{slug}__act button::before {{ background-image: url("{on}"); }}')
    return "\n".join(rules)


SHELL_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Manrope:wght@400;500;600;700;800&display=swap');
header, footer, #MainMenu, [data-testid="stHeader"], [data-testid="stToolbar"], [data-testid="stDecoration"],
[data-testid="stSidebarCollapseButton"], [data-testid="stSidebarHeader"], [data-testid="collapsedControl"],
[data-testid="stExpandSidebarButton"] { display: none !important; }
.stApp { background: #f6f8fc !important; }
.stApp .block-container, .stApp [data-testid="stMainBlockContainer"] { padding-top: 132px !important; }
/* style-only markdown blocks (injected CSS) must not add a 24px flex gap */
[data-testid="stElementContainer"]:has(style):not(:has(.u, .pd, .tb, .sb-brand, .ph-wrap)) { display: none !important; }
[data-testid="stElementContainer"]:has(.tb) { height: 0 !important; margin: 0 !important; min-height: 0 !important; }

/* ---------------- sidebar ---------------- */
[data-testid="stSidebar"] { width: 305px !important; min-width: 305px !important; max-width: 305px !important; border: none;
  background: linear-gradient(185deg, #0b2250 0%, #08193c 55%, #0a1c42 100%) !important; }
[data-testid="stSidebar"] > div:first-child { width: 305px !important; background: transparent !important; }
[data-testid="stSidebarContent"] { background: transparent !important; }
[data-testid="stSidebarUserContent"] { padding: 20px 18px 12px 18px !important; }
[data-testid="stSidebarContent"], [data-testid="stSidebarUserContent"] { overflow-x: hidden !important; scrollbar-width: none; }
[data-testid="stSidebarContent"]::-webkit-scrollbar { display: none; }
[data-testid="stSidebar"] [data-testid="stVerticalBlock"] { gap: 4px !important; }
[data-testid="stSidebar"] *, .tb, .tb * { font-family: 'Manrope', -apple-system, 'Segoe UI', sans-serif; }
[data-testid="stSidebar"] h1, [data-testid="stSidebar"] p { margin: 0 !important; padding: 0 !important; }

.sb-brand { display: flex; align-items: center; gap: 14px; padding: 2px 16px clamp(8px, 2.4vh, 22px) 16px; }
.sb-logo { width: 46px; height: 46px; border-radius: 14px; background: linear-gradient(135deg, #3b82f6, #7c4dff);
  display: flex; align-items: center; justify-content: center; box-shadow: 0 8px 22px rgba(79,70,229,.45); }
.sb-name { font-size: 1.5rem; font-weight: 700; color: #fff; letter-spacing: -.02em; line-height: 1.1; }
.sb-tag { font-size: .74rem; color: #8ea3cc; margin-top: 5px; }
.sb-label { font-size: .64rem; font-weight: 700; letter-spacing: .2em; color: #7f93b8; padding: 8px 10px 8px 10px; }

[class*="st-key-nav_"] button { position: relative; width: 100%; height: 46px; justify-content: flex-start !important; padding: 0 16px 0 54px !important;
  border: none !important; background: transparent !important; border-radius: 12px !important; box-shadow: none !important; }
[class*="st-key-nav_"] button > div { width: 100%; justify-content: flex-start !important; }
[class*="st-key-nav_"] button p { text-align: left !important; font-size: .98rem !important; font-weight: 500 !important; color: #c3d2ec !important; }
[class*="st-key-nav_"] button:hover { background: rgba(255,255,255,.07) !important; }
[class*="st-key-nav_"] button::before { content: ""; position: absolute; left: 18px; top: 50%; width: 22px; height: 22px; transform: translateY(-50%);
  background-repeat: no-repeat; background-size: contain; }
[class*="st-key-nav_"][class*="__act"] button { background: #2f66f5 !important; box-shadow: 0 10px 22px rgba(47,102,245,.35) !important; }
[class*="st-key-nav_"][class*="__act"] button p { color: #fff !important; font-weight: 600 !important; }

.st-key-side_help { position: relative; overflow: hidden; margin-top: clamp(6px, 1.6vh, 16px); padding: 16px 16px 16px 16px; border-radius: 18px;
  border: 1px solid rgba(255,255,255,.14); background: rgba(255,255,255,.04); }
.st-key-side_help::before { content: ""; position: absolute; right: -34px; top: -34px; width: 110px; height: 110px; border-radius: 50%; background: rgba(124,77,255,.28); }
.st-key-side_help [data-testid="stVerticalBlock"] { gap: 0 !important; position: relative; }
.sb-help-ic { width: 38px; height: 38px !important; flex-shrink: 0; border-radius: 11px; background: linear-gradient(135deg, #4f8bf5, #8b5cf6); display: flex; align-items: center; justify-content: center; margin-bottom: 10px; }
[data-testid="stSidebar"] p.sb-help-t { font-size: 1.02rem !important; font-weight: 700 !important; color: #fff !important; }
[data-testid="stSidebar"] p.sb-help-s { font-size: .8rem !important; color: #9bb0d6 !important; margin: 3px 0 10px 0 !important; }
.st-key-side_chatnow button { width: 100%; height: 38px; background: #fff !important; border: none !important; border-radius: 10px !important; justify-content: center; }
.st-key-side_chatnow button p { color: #0b1530 !important; font-size: .82rem !important; font-weight: 700 !important; }
.st-key-side_logout button { width: 100%; height: 38px; background: transparent !important; border: 1px solid rgba(255,255,255,.14) !important; border-radius: 10px !important; box-shadow: none !important; }
.st-key-side_logout button p { color: #aebfdc !important; font-size: .76rem !important; font-weight: 600 !important; }
.st-key-side_logout button:hover { background: rgba(255,255,255,.07) !important; }
.st-key-side_logout { margin-top: clamp(4px, 1.2vh, 12px); }
.sb-foot { display: flex; align-items: center; gap: 12px; padding: clamp(6px, 1.4vh, 14px) 16px 0 16px; }
.sb-foot .ph { width: 38px; height: 38px; border-radius: 10px; background: rgba(255,255,255,.1); color: #c3d2ec; font-weight: 800; font-size: .74rem; display: flex; align-items: center; justify-content: center; }
.sb-foot b { display: block; font-size: .8rem; color: #fff; } .sb-foot span { display: block; font-size: .66rem; color: #6f86b0; margin-top: 3px; }

/* ---------------- top bar ---------------- */
.tb { position: fixed; top: 0; left: 305px; right: 0; height: 88px; z-index: 1000; background: #fff; border-bottom: 1px solid #e8edf5;
  display: flex; align-items: center; justify-content: flex-end; gap: 14px; padding: 0 36px; }
.tb-ib { position: relative; width: 48px; height: 48px; border-radius: 12px; border: 1px solid #e8edf5; background: #fff; display: flex; align-items: center; justify-content: center; color: #0b1530; box-shadow: 0 1px 3px rgba(15,23,42,.05); }
.tb-ib i { position: absolute; top: 11px; right: 12px; width: 8px; height: 8px; border-radius: 50%; background: #ef4444; border: 2px solid #fff; box-sizing: content-box; }
.tb-sep { width: 1px; height: 40px; background: #e8edf5; margin: 0 8px 0 6px; }
.tb-ava { width: 48px; height: 48px; border-radius: 50%; background: linear-gradient(135deg, #3b82f6, #7c4dff); color: #fff; font-weight: 800; font-size: .86rem; display: flex; align-items: center; justify-content: center; }
.tb-user { margin-left: 2px; margin-right: 18px; } .tb-user b { display: block; font-size: .86rem; color: #0b1530; } .tb-user span { display: block; font-size: .72rem; color: #7b879c; margin-top: 3px; }
.tb-chev { color: #0b1530; display: flex; }
/* ---------------- header dropdowns ---------------- */
.tb-dd { position: relative; display: flex; align-items: center; }
.tb-trig { cursor: pointer; user-select: none; }
.tb-ib { transition: background .15s, border-color .15s; } .tb-ib:hover, .tb-dd.open .tb-ib { background: #f1f5fb; border-color: #d6dfee; }
.tb-usr { display: flex; align-items: center; gap: 12px; padding: 4px 10px 4px 4px; border-radius: 14px; transition: background .15s; } .tb-usr:hover, .tb-dd.open .tb-usr { background: #f1f5fb; }
.tb .tb-user { margin: 0; }
.tb-chev svg { transition: transform .2s; } .tb-dd.open .tb-chev svg { transform: rotate(180deg); }
.tb-panel { display: none; position: fixed; top: 80px; right: 24px; width: 360px; max-width: calc(100vw - 24px); max-height: calc(100vh - 100px); overflow-y: auto;
  background: #fff; border: 1px solid #e8edf5; border-radius: 16px; box-shadow: 0 18px 48px rgba(15,23,42,.16); z-index: 1200; animation: tbpop .16s ease-out; }
.tb-panel-u { width: 300px; }
@keyframes tbpop { from { opacity: 0; transform: translateY(-6px); } to { opacity: 1; transform: none; } }
.tb-dd.open .tb-panel { display: block; }
.tb-ph { display: flex; justify-content: space-between; align-items: center; padding: 16px 18px; border-bottom: 1px solid #eef2f8; }
.tb-ph b { font-size: .95rem; color: #0b1530; } .tb-ph-u { justify-content: flex-start; gap: 12px; background: #f8faff; }
.tb-ph-u b { display: block; font-size: .9rem; color: #0b1530; } .tb-ph-u span:not(.tb-ava) { display: block; font-size: .72rem; color: #7b879c; margin-top: 3px; }
.tb-mark { font-size: .74rem; font-weight: 700; color: #2748d8; cursor: pointer; } .tb-mark:hover { text-decoration: underline; }
.tb-n, .tb-l { display: flex; gap: 12px; padding: 13px 18px; align-items: flex-start; cursor: pointer; border-bottom: 1px solid #f1f4f9; transition: background .12s; position: relative; }
.tb-n:hover, .tb-l:hover { background: #f6f8fc; }
.tb-n.unread { background: #f7f9ff; } .tb-n.unread::after { content: ""; position: absolute; right: 18px; top: 20px; width: 8px; height: 8px; border-radius: 50%; background: #2f66f5; }
body.ph-notif-read .tb-n.unread { background: transparent; } body.ph-notif-read .tb-n.unread::after, body.ph-notif-read .tb-ib i { display: none; }
.tb-n-ic { width: 36px; height: 36px; border-radius: 10px; display: flex; align-items: center; justify-content: center; flex-shrink: 0; }
.tb-n b, .tb-l b { display: block; font-size: .84rem; color: #0b1530; line-height: 1.3; } .tb-n span, .tb-l span { display: block; font-size: .74rem; color: #7b879c; margin-top: 3px; line-height: 1.35; }
.tb-n em { display: block; font-style: normal; font-size: .68rem; color: #a0aabb; margin-top: 4px; }
.tb-pf { text-align: center; padding: 13px; font-size: .8rem; font-weight: 700; color: #2748d8; cursor: pointer; } .tb-pf:hover { background: #f6f8fc; }
.tb-out { border-bottom: none; } .tb-out b { color: #dc2626; }
@media (max-width: 900px) { .tb-panel { right: 12px; top: 76px; } }
/* ---------------- slide in / out (we own the sidebar state; Streamlit's own collapse is neutralised) ---------------- */
[data-testid="stSidebar"], [data-testid="stSidebar"][aria-expanded="false"], [data-testid="stSidebar"][aria-expanded="true"] {
  position: fixed !important; top: 0 !important; left: 0 !important; height: 100vh !important; z-index: 1100 !important;
  margin-left: 0 !important; transform: translateX(0) !important; visibility: visible !important;
  transition: transform .32s cubic-bezier(.4,0,.2,1), box-shadow .32s !important; }
[data-testid="stSidebar"] > div:first-child { transform: none !important; opacity: 1 !important; visibility: visible !important; }
body.ph-sb-closed [data-testid="stSidebar"], body.ph-sb-closed [data-testid="stSidebar"][aria-expanded] { transform: translateX(-105%) !important; box-shadow: none; }
[data-testid="stMain"] { margin-left: 305px; width: calc(100% - 305px) !important; min-width: 0 !important; flex: 0 0 auto !important; transition: margin-left .32s cubic-bezier(.4,0,.2,1), width .32s cubic-bezier(.4,0,.2,1); }
body.ph-sb-closed [data-testid="stMain"] { margin-left: 0; width: 100% !important; }
.tb { transition: left .32s cubic-bezier(.4,0,.2,1); }
body.ph-sb-closed .tb { left: 0; }
.tb-menu { position: absolute; left: 24px; top: 20px; width: 48px; height: 48px; border-radius: 12px; border: 1px solid #e8edf5; background: #fff; color: #0b1530;
  display: flex; align-items: center; justify-content: center; cursor: pointer; box-shadow: 0 1px 3px rgba(15,23,42,.05); transition: background .15s; }
.tb-menu:hover { background: #f1f5fb; }
.tb-menu { display: none; } body.ph-sb-closed .tb-menu { display: flex; }
.eb-edge { position: fixed; top: 90px; left: 288px; width: 34px; height: 34px; border-radius: 50%; background: #fff; border: 1px solid #e3e8f0; box-shadow: 0 2px 10px rgba(15,23,42,.2);
  display: flex; align-items: center; justify-content: center; color: #0b1530; cursor: pointer; z-index: 1200; transition: left .32s cubic-bezier(.4,0,.2,1), opacity .2s; }
.eb-edge:hover { background: #f1f5fb; }
body.ph-sb-closed .eb-edge { left: -60px; opacity: 0; pointer-events: none; }
[data-testid="stSidebar"] [data-testid="stElementContainer"], [data-testid="stSidebar"] [data-testid="stMarkdown"], [data-testid="stSidebar"] [data-testid="stMarkdownContainer"], [data-testid="stSidebar"] [data-testid="stMarkdownContainer"] > div { flex-shrink: 0 !important; height: auto !important; margin-bottom: 0 !important; }
[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] > div.sb-help-ic { height: 38px !important; }
@media (max-height: 820px) { [data-testid="stSidebar"] [data-testid="stMarkdownContainer"] > div.sb-help-ic { height: 30px !important; } }
/* sidebar scales with the viewport height so brand, nav, help card and sign out always fit */
[data-testid="stSidebarUserContent"] { padding-top: clamp(10px, 2.2vh, 20px) !important; padding-bottom: 8px !important; }
[class*="st-key-nav_"] button { height: clamp(34px, calc((100vh - 545px) / 8), 46px) !important; }
[class*="st-key-nav_"] button p { font-size: clamp(.86rem, 1.7vh, .98rem) !important; }
.sb-label { line-height: 1.2 !important; padding: 4px 18px clamp(4px, 1vh, 10px) 18px !important; margin-bottom: 0; }
[data-testid="stSidebar"] [data-testid="stVerticalBlock"] { gap: clamp(1px, .4vh, 4px) !important; }
@media (max-height: 820px) {
  .sb-brand { padding: 0 16px 6px 16px; } .sb-logo { width: 40px; height: 40px; border-radius: 12px; } .sb-name { font-size: 1.3rem; } .sb-tag { margin-top: 2px; }
  .st-key-side_help { margin-top: 6px; padding: 10px 14px; border-radius: 14px; }
  .sb-help-ic { width: 30px; height: 30px !important; border-radius: 9px; margin-bottom: 6px; } .sb-help-ic svg { width: 18px; height: 18px; }
  [data-testid="stSidebar"] p.sb-help-t { font-size: .92rem !important; } [data-testid="stSidebar"] p.sb-help-s { margin: 1px 0 6px 0 !important; font-size: .74rem !important; }
  .st-key-side_chatnow button, .st-key-side_logout button { height: 32px; min-height: 32px; }
  .st-key-side_logout { margin-top: 4px; } .sb-foot { padding-top: 6px; } .sb-foot .ph { width: 32px; height: 32px; }
}
@media (max-height: 680px) { .sb-foot { display: none; } }
/* ---------------- responsive ---------------- */
@media (max-width: 1280px) {
  .pd-stats, .u-stats { grid-template-columns: repeat(2, 1fr) !important; }
  .pd-grid2, .pd-grid3 { grid-template-columns: 1fr !important; }
}
@media (max-width: 1100px) {
  [data-testid="stHorizontalBlock"]:has(> [data-testid="stColumn"]) { flex-wrap: wrap !important; }
  [data-testid="stHorizontalBlock"]:has(> [data-testid="stColumn"]) > [data-testid="stColumn"] { flex: 1 1 100% !important; min-width: 100% !important; width: 100% !important; }
}
@media (max-width: 900px) {
  [data-testid="stMain"], body.ph-sb-closed [data-testid="stMain"] { margin-left: 0 !important; width: 100% !important; }
  .tb, body.ph-sb-closed .tb { left: 0 !important; padding: 0 16px; gap: 10px; }
  body:not(.ph-sb-closed) [data-testid="stSidebar"] { box-shadow: 0 0 0 100vmax rgba(8,20,50,.45), 12px 0 40px rgba(0,0,0,.3); }
  .stApp .block-container, .stApp [data-testid="stMainBlockContainer"] { padding-left: 20px !important; padding-right: 20px !important; }
  .tb-menu { left: 16px; display: flex; } .eb-edge { top: 96px; } .tb-user { display: none; } .tb-chev { display: none; }
  .pd-top { flex-direction: column; align-items: flex-start; gap: 16px; } .pd-hello { font-size: 2rem !important; }
  .pd-metrics, .u-metrics { grid-template-columns: repeat(2, 1fr) !important; row-gap: 14px; }
}
@media (max-width: 640px) {
  .pd-stats, .u-stats, .pd-qa, .pd-io, .sk-facts { grid-template-columns: 1fr !important; }
  .pd-card { padding: 18px; } .tb-sep { display: none; }
  .pd-date { width: 100%; }
}
/* ---------------- responsive: shared pages (tables, calendars, page headers) ---------------- */
.u-cal, .hd-cal, .pd-cal { grid-template-columns: repeat(7, minmax(0, 1fr)) !important; }
.u-cell, .hd-cell { min-width: 0; overflow: hidden; }
@media (max-width: 900px) {
  .u table.u-table { display: block !important; overflow-x: auto; -webkit-overflow-scrolling: touch; } .u table.u-table th, .u table.u-table td { white-space: nowrap; }
  [class*="st-key-uhead_"] { flex-wrap: wrap !important; row-gap: 16px !important; } [class*="st-key-uhead_"] > * { min-width: 0; }
  [class*="st-key-att_search"] { width: 100% !important; flex: 1 1 100% !important; }
  .u-card { padding: 20px 18px; }
  [class*="st-key-uhead_"] > [data-testid="stElementContainer"]:not(:first-child), [class*="st-key-uhead_"] > [data-testid="stLayoutWrapper"]:not(:first-child) { margin-top: 8px; }
  [class*="st-key-uchead_"] { flex-wrap: wrap !important; row-gap: 12px !important; }
  [class*="st-key-mnav_"] { flex-wrap: nowrap !important; justify-content: space-between !important; width: 100% !important; max-width: 100% !important; min-width: 0 !important; margin-left: 0 !important; }
}
@media (max-width: 640px) {
  .u-cal, .hd-cal { gap: 4px !important; } .u-cell, .hd-cell { height: 54px; padding: 6px; border-radius: 8px; }
  [class*="st-key-uchead_"] > * { flex: 1 1 100% !important; min-width: 0 !important; }
  .u-cell .t, .hd-cell .t { display: none; } .u-cell .n, .hd-cell .n { white-space: nowrap; font-size: .66rem; } .u-cell i, .hd-cell i { right: 5px; top: 7px; }
  .u-dow, .hd-dow { padding: 0 2px 4px 2px; font-size: .56rem; }
  .u-title { font-size: 2rem !important; }
}
</style>
"""


TOGGLE_JS = """<script>
(function () {
  var d = window.parent.document, w = window.parent;
  d.body.setAttribute('data-ph', 'emp');
  if (w.__phSb) return; w.__phSb = true;
  var pref = null; try { pref = w.sessionStorage.getItem('ph-sb'); } catch (e) {}
  if (pref === 'closed' || (pref === null && w.innerWidth <= 900)) d.body.classList.add('ph-sb-closed');
  if (pref === 'open' && w.innerWidth > 900) d.body.classList.remove('ph-sb-closed');
  try { if (w.sessionStorage.getItem('ph-notif') === 'read') d.body.classList.add('ph-notif-read'); } catch (e) {}
  var lastNarrow = w.innerWidth <= 900;
  w.addEventListener('resize', function () { var n = w.innerWidth <= 900; if (n !== lastNarrow) { lastNarrow = n; d.body.classList.toggle('ph-sb-closed', n); } });
  var MAP = {attendance:'attendance', leave:'leave', payroll:'payroll', cv:'cv', skills:'cv', holidays:'holidays', announcements:'announcements', ai:'ai', dashboard:'dashboard'};
  function closeDD() { d.querySelectorAll('.tb-dd.open').forEach(function (x) { x.classList.remove('open'); }); }
  d.addEventListener('keydown', function (e) { if (e.key === 'Escape' && d.body.getAttribute('data-ph') === 'emp') closeDD(); });
  d.addEventListener('click', function (e) {
    if (d.body.getAttribute('data-ph') !== 'emp') return;
    var t = e.target; if (!t.closest) return;
    if (d.body.getAttribute('data-ph') !== 'emp') return;
    // narrow screens: tapping outside the drawer closes it
    if (w.innerWidth <= 900 && !d.body.classList.contains('ph-sb-closed') && !t.closest('[data-testid="stSidebar"]') && !t.closest('.ph-sb-tg')) d.body.classList.add('ph-sb-closed');
    // narrow screens: sidebar buttons close the drawer
    if (w.innerWidth <= 900 && t.closest('[data-testid="stSidebar"] button')) d.body.classList.add('ph-sb-closed');
    // header dropdowns
    var trig = t.closest('.tb-trig');
    if (trig) { var dd = trig.closest('.tb-dd'), was = dd.classList.contains('open'); closeDD(); if (!was) dd.classList.add('open'); return; }
    if (t.closest('.tb-mark')) { d.body.classList.add('ph-notif-read'); try { w.sessionStorage.setItem('ph-notif', 'read'); } catch (e2) {} return; }
    // anything marked .go navigates by pressing the matching sidebar button
    var g = t.closest('.go');
    if (g) {
      var m = /go-([a-z]+)/.exec(g.className); var key = m && m[1];
      if (key === 'ai' || MAP[key]) {
        var b = d.querySelector('[class*="st-key-nav_' + MAP[key] + '"] button'); closeDD(); if (b) { b.click(); } return;
      }
      if (key === 'logout') { var lo = d.querySelector('[class*="st-key-side_logout"] button'); closeDD(); if (lo) lo.click(); return; }
    }
    if (!t.closest('.tb-panel')) closeDD();
    if (t.closest('.ph-sb-tg')) {
      var c = d.body.classList.toggle('ph-sb-closed');
      try { w.sessionStorage.setItem('ph-sb', c ? 'closed' : 'open'); } catch (e3) {}
    }
  }, true);
})();
</script>"""


def render_shell(active: str, role_label: str = "Employee") -> None:
    """Draw the sidebar + top bar. `active` is the current page name."""
    s = st.session_state
    name = s.get("profile", {}).get("name", "John Carter")
    initials = "".join(w[0] for w in name.split()[:2]).upper()

    st.markdown(compact(SHELL_CSS) + "\n<style>\n" + _nav_css() + "\n</style>", unsafe_allow_html=True)

    notif_html = "".join(
        f'<div class="tb-n go go-{g} {"unread" if u else ""}"><div class="tb-n-ic" style="background:{bg};color:{fg}">{_svg(ic, 18)}</div>'
        f'<div><b>{esc(t)}</b><span>{esc(sub)}</span><em>{esc(when)}</em></div></div>'
        for t, sub, when, ic, bg, fg, g, u in NOTIFS)
    help_html = "".join(
        f'<div class="tb-l go go-{g}"><div class="tb-n-ic" style="background:{bg};color:{fg}">{_svg(ic, 18)}</div><div><b>{esc(t)}</b><span>{esc(sub)}</span></div></div>'
        for t, sub, ic, bg, fg, g in HELP_ITEMS)
    st.markdown(compact(f"""
    <span class="eb-edge ph-sb-tg" title="Collapse sidebar">{_svg("chevl", 18)}</span>
    <div class="tb"><span class="tb-menu ph-sb-tg" title="Open menu">{_svg("menu", 22)}</span>
    <div class="tb-dd" data-dd="help"><span class="tb-ib tb-trig" title="Help">{_svg("help", 22)}</span>
      <div class="tb-panel"><div class="tb-ph"><b>Help &amp; support</b></div>{help_html}</div></div>
    <div class="tb-dd" data-dd="bell"><span class="tb-ib tb-trig" title="Notifications">{_svg("bell", 22)}<i></i></span>
      <div class="tb-panel"><div class="tb-ph"><b>Notifications</b><span class="tb-mark">Mark all as read</span></div>{notif_html}
      <div class="tb-pf go go-announcements">View all announcements</div></div></div>
    <span class="tb-sep"></span>
    <div class="tb-dd" data-dd="user"><div class="tb-trig tb-usr"><span class="tb-ava">{esc(initials)}</span>
      <div class="tb-user"><b>{esc(name)}</b><span>{esc(role_label)}</span></div><span class="tb-chev">{_svg("chevd", 18)}</span></div>
      <div class="tb-panel tb-panel-u"><div class="tb-ph tb-ph-u"><span class="tb-ava">{esc(initials)}</span><div><b>{esc(name)}</b><span>{esc(role_label)} · {esc(s.get("profile", {}).get("email", "john.carter@peoplehub.com"))}</span></div></div>
      <div class="tb-l go go-cv"><div class="tb-n-ic" style="background:#eef2ff;color:#4338ca">{_svg("user", 18)}</div><div><b>My profile</b><span>CV, skills and experience</span></div></div>
      <div class="tb-l go go-payroll"><div class="tb-n-ic" style="background:#e8f1ff;color:#2563eb">{_svg("wallet", 18)}</div><div><b>Payslips</b><span>Salary and tax documents</span></div></div>
      <div class="tb-l go go-leave"><div class="tb-n-ic" style="background:#f1eaff;color:#7c3aed">{_svg("calendar", 18)}</div><div><b>My leave</b><span>Balance and requests</span></div></div>
      <div class="tb-l tb-out go go-logout"><div class="tb-n-ic" style="background:#fee9e9;color:#dc2626">{_svg("logout", 18)}</div><div><b>Sign out</b></div></div></div></div>
    </div>
    """), unsafe_allow_html=True)

    with st.sidebar:
        st.markdown(compact(f"""
        <div class="sb-brand"><div class="sb-logo"><svg width="32" height="32" viewBox="0 0 28 28" fill="none">
        <rect x="4.5" y="9" width="4.6" height="14" rx="2.3" fill="#fff" transform="rotate(-10 6.8 16)"/>
        <rect x="11.7" y="4.5" width="4.6" height="19" rx="2.3" fill="#fff"/>
        <rect x="18.9" y="8" width="4.6" height="15" rx="2.3" fill="#fff" transform="rotate(10 21.2 15.5)"/></svg></div>
        <div><div class="sb-name">PeopleHub</div><div class="sb-tag">Work • Grow • Belong</div></div></div>
        <div class="sb-label">WORKSPACE</div>
        """), unsafe_allow_html=True)

        for page, slug, _ in NAV:
            on = page == active
            st.button(page, key=f"nav_{slug}" + ("__act" if on else ""), use_container_width=True,
                      on_click=go_to, args=(page,))

        with st.container(key="side_help"):
            st.markdown(compact(f"""
            <div class="sb-help-ic">{_svg("sparkles", 22, "#fff")}</div>
            <p class="sb-help-t">Need help?</p><p class="sb-help-s">Ask our AI Assistant</p>
            """), unsafe_allow_html=True)
            st.button("Chat Now  ›", key="side_chatnow", use_container_width=True, on_click=go_to, args=("AI Assistant",))

        st.button("Sign out", key="side_logout", use_container_width=True, on_click=_logout)
        st.markdown(compact("""
        <div class="sb-foot"><div class="ph">PH</div><div><b>PeopleHub Inc.</b><span>Employee Portal v2.4</span></div></div>
        """), unsafe_allow_html=True)

    # st.markdown strips <script>; a zero-height iframe can attach the toggle to the parent page.
    components.html(TOGGLE_JS, height=0)


def _logout() -> None:
    for k in list(st.session_state.keys()):
        del st.session_state[k]