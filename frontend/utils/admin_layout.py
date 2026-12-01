"""
HR / Admin portal shell + shared building blocks.

    from utils.admin_layout import render_admin_shell, admin_head, toolbar, act, ...

* render_admin_shell(active)  - dark sidebar (slide in / out), fixed breadcrumb top bar.
* admin_head(title, subtitle) - eyebrow + big title + date card.
* toolbar(prefix, placeholder) - search box on the left, a container for the buttons on the right.
* HTML tables/cards can't hold Streamlit buttons, so every clickable thing inside them is a
  <span class="aact aact-KEY"> that the shell JS turns into a click on a hidden st.button
  registered with act("KEY", callback, ...). Cards that only navigate use  class="ago go-<slug>".
"""
from __future__ import annotations

import csv
import io
from datetime import datetime

import streamlit as st

from services.api_client import guarded
from services.auth_service import logout
from utils import store
from utils.layout import SHELL_CSS, SHELL_ICONS, _data_uri, _svg
from utils.ui import compact, esc, go_to, inject_css

SHELL_ICONS.update({
    "users": '<path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M22 21v-2a4 4 0 0 0-3-3.87M16 3.13a4 4 0 0 1 0 7.75"/>',
    "briefcase": '<rect x="2" y="7" width="20" height="14" rx="2"/><path d="M16 21V5a2 2 0 0 0-2-2h-4a2 2 0 0 0-2 2v16"/>',
    "barchart": '<path d="M3 3v18h18"/><path d="M8 17V9M13 17V5M18 17v-6"/>',
    "card": '<rect x="3" y="4" width="18" height="16" rx="2"/><path d="M3 9h18M7 14h4"/>',
    "search": '<circle cx="11" cy="11" r="8"/><path d="m21 21-4.3-4.3"/>',
    "chevl": '<path d="m15 18-6-6 6-6"/>',
})

ADMIN_NAV = [  # (page name, slug, icon)
    ("Overview", "overview", "grid"),
    ("Employees", "employees", "users"),
    ("Attendance", "attendance", "clock"),
    ("Leave Requests", "leave", "calendar"),
    ("Payroll", "payroll", "card"),
    ("Projects", "projects", "briefcase"),
    ("Announcements", "announcements", "megaphone"),
    ("Holidays", "holidays", "calendar"),
    ("Reports", "reports", "barchart"),
    ("AI Assistant", "ai", "sparkles"),
]
PAGE_OF = {slug: page for page, slug, _ in ADMIN_NAV}
SLUG_OF = {page: slug for page, slug, _ in ADMIN_NAV}


def admin_name() -> str:
    return st.session_state.get("user_name") or "HR Admin"


# ======================================================================================
# CSS
# ======================================================================================
ADMIN_CSS = """
<style>
.stApp .block-container, .stApp [data-testid="stMainBlockContainer"] { padding-top: 92px !important; padding-bottom: 64px !important; }
/* ---- sidebar ---- */
.sb-tag.ab { font-size: .6rem; letter-spacing: .2em; color: #7f93b8; margin-top: 6px; }
[data-testid="stSidebar"] [data-testid="stSidebarUserContent"] > div > [data-testid="stVerticalBlock"] { min-height: calc(100vh - 36px); }
[data-testid="stSidebar"] [data-testid="stElementContainer"]:has(.ab-user) { margin-top: auto; }
.ab-user { display: flex; align-items: center; gap: 12px; padding: 16px 12px 4px 12px; border-top: 1px solid rgba(255,255,255,.1); margin-top: 8px; }
.ab-user .av { width: 42px; height: 42px; border-radius: 12px; background: linear-gradient(135deg, #4f6bf0, #7c4dff); color: #fff; font-weight: 800; font-size: .8rem; display: flex; align-items: center; justify-content: center; flex-shrink: 0; }
.ab-user b { display: block; font-size: .84rem; color: #fff; } .ab-user span.r { display: block; font-size: .68rem; color: #7f93b8; margin-top: 3px; }
[class*="st-key-nav_"] button { height: clamp(32px, calc((100vh - 330px) / 10 - 4px), 46px) !important; }
.st-key-side_logout, [data-testid="stElementContainer"]:has(.st-key-side_logout) { display: none !important; }
[class*="st-key-nav_"] button::after { position: absolute; right: 16px; top: 50%; transform: translateY(-50%); }
/* ---- top bar ---- */
.tb.ab-tb { justify-content: space-between; }
.ab-crumb { display: flex; align-items: center; gap: 10px; font-size: .86rem; color: #8b96a8; white-space: nowrap; transition: padding .32s; }
.ab-crumb b { color: #0b1530; font-weight: 700; } .ab-crumb i { font-style: normal; color: #c1c9d6; }
body.ph-sb-closed .ab-crumb { padding-left: 64px; }
.ab-right { display: flex; align-items: center; gap: 12px; }
.ab-tb .tb-ib { width: 44px; height: 44px; } .ab-tb .tb-ib i { top: 9px; right: 10px; }
.ab-so { height: 44px; padding: 0 16px; border: 1px solid #e8edf5; border-radius: 12px; color: #dc2626; font-size: .78rem; font-weight: 700; display: flex; align-items: center; cursor: pointer; background: #fff; transition: background .15s; box-shadow: 0 1px 3px rgba(15,23,42,.05); }
.ab-so:hover { background: #fff5f5; }
.ab-tb .tb-ava { width: 46px; height: 46px; border-radius: 14px; font-size: .84rem; cursor: pointer; }
.ab-tb .tb-menu { display: none; }
body.ph-sb-closed .ab-tb .tb-menu { display: flex; }
.ab-tb .tb-usr { padding: 0; }
.ab-edge { position: fixed; top: 90px; left: 288px; width: 34px; height: 34px; border-radius: 50%; background: #fff; border: 1px solid #e3e8f0; box-shadow: 0 2px 10px rgba(15,23,42,.2); display: flex; align-items: center; justify-content: center; color: #0b1530; cursor: pointer; z-index: 1200; transition: left .32s cubic-bezier(.4,0,.2,1), opacity .2s; }
.ab-edge:hover { background: #f1f5fb; }
body.ph-sb-closed .ab-edge { left: -60px; opacity: 0; pointer-events: none; }
.tb-panel-u .tb-ph-u .tb-ava { width: 42px; height: 42px; border-radius: 12px; flex-shrink: 0; }
/* ---- hidden bridge buttons ---- */
.st-key-acts, [data-testid="stLayoutWrapper"]:has(> .st-key-acts), [data-testid="stElementContainer"]:has(.st-key-acts) { display: none !important; }
.aact, .ago { cursor: pointer; }
@media (max-width: 900px) {
  .ab-tb .tb-menu { display: flex; }
  .ab-crumb, body.ph-sb-closed .ab-crumb { padding-left: 64px; }
  .tb.ab-tb { padding: 0 14px; }
  .ab-edge { top: 96px; }
}
@media (max-width: 640px) {
  .ab-so { display: none; } .ab-crumb i, .ab-crumb .root { display: none; } .ab-crumb, body.ph-sb-closed .ab-crumb { padding-left: 62px; }
  .ab-right { gap: 8px; } .ab-tb .tb-ib { width: 40px; height: 40px; }
}
</style>
"""

PAGE_CSS = """
<style>
/* ---- page head ---- */
.a-eye { font-size: .62rem; font-weight: 800; letter-spacing: .2em; color: #2563eb; }
.u .a-title { font-size: 2.2rem !important; font-weight: 500 !important; letter-spacing: -.035em; color: #0b1530 !important; margin-top: 14px !important; line-height: 1.1 !important; }
.u .a-sub { font-size: .9rem !important; color: #6b7a90 !important; margin-top: 12px !important; line-height: 1.4 !important; }
.a-date { background: #fff; border: 1px solid #e8edf5; border-radius: 14px; padding: 15px 20px; min-width: 190px; box-shadow: 0 1px 3px rgba(15,23,42,.04); }
.a-date b { display: block; font-size: .8rem; color: #0b1530; } .a-date span { display: block; font-size: .64rem; color: #6d8bb8; margin-top: 6px; }
.u .u-ct { font-size: 1.12rem !important; font-weight: 500 !important; letter-spacing: -.015em; }
.u .u-cs { color: #7f93b2 !important; font-size: .68rem !important; }
[class*="st-key-uhead_adm"] { margin-bottom: 0; }
/* ---- toolbar ---- */
[class*="st-key-uhead_tb_"] { align-items: center !important; margin-bottom: 0 !important; flex-wrap: wrap; }
[class*="st-key-asr_"] { width: 387px !important; flex: 0 0 auto !important; max-width: 100%; }
[class*="st-key-asr_"] input { padding-left: 40px !important; font-size: .76rem; background-repeat: no-repeat; background-position: 14px center; background-size: 16px;
  background-image: url("data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' width='16' height='16' viewBox='0 0 24 24' fill='none' stroke='%237b879c' stroke-width='1.8' stroke-linecap='round' stroke-linejoin='round'><circle cx='11' cy='11' r='8'/><path d='m21 21-4.3-4.3'/></svg>"); }
[class*="st-key-asr_"] div[data-baseweb="input"], [class*="st-key-asr_"] div[data-baseweb="base-input"], [class*="st-key-asr_"] input { background-color: #fff !important; }
[class*="st-key-asr_"] div[data-baseweb="input"] { border: 1px solid #e3e8f0 !important; border-radius: 12px !important; height: 48px; }
[class*="st-key-uhead_tb_"] { margin-top: 6px; }
[class*="st-key-atb_"] { margin-left: auto !important; width: fit-content !important; flex: 0 0 auto !important; gap: 12px !important; }
[class*="st-key-atb_"] [data-testid="stElementContainer"] { width: auto !important; }
/* ---- form controls inside cards / dialogs ---- */
[class*="st-key-uc_"] [data-baseweb="input"], [class*="st-key-uc_"] [data-baseweb="textarea"], [class*="st-key-uc_"] [data-baseweb="select"] > div,
[data-testid="stDialog"] [data-baseweb="input"], [data-testid="stDialog"] [data-baseweb="textarea"], [data-testid="stDialog"] [data-baseweb="select"] > div {
  background: #fff !important; border: 1px solid #e3e8f0 !important; border-radius: 10px !important; }
[class*="st-key-uc_"] [data-baseweb="input"] input, [class*="st-key-uc_"] textarea { font-size: .78rem !important; }
[class*="st-key-uc_"] label p, [data-testid="stDialog"] label p { font-size: .68rem !important; font-weight: 700 !important; color: #0b1530 !important; }
[class*="st-key-uc_"] [data-baseweb="select"] > div { min-height: 44px; font-size: .78rem; }
[class*="st-key-uc_"] [data-baseweb="input"] { min-height: 44px; }
[class*="st-key-uc_"] [data-testid="stForm"], [data-testid="stDialog"] [data-testid="stForm"] { border: none !important; padding: 0 !important; }
/* newer Streamlit (react-aria) form controls */
[class*="st-key-uc_"] [data-testid="stTextInputRootElement"], [class*="st-key-uc_"] [data-testid="stTextAreaRootElement"],
[class*="st-key-uc_"] [data-testid="stSelectbox"] [role="group"], [class*="st-key-uc_"] [data-testid="stDateInputField"],
[data-testid="stDialog"] [data-testid="stTextInputRootElement"], [data-testid="stDialog"] [data-testid="stTextAreaRootElement"],
[data-testid="stDialog"] [data-testid="stSelectbox"] [role="group"], [data-testid="stDialog"] [data-testid="stDateInputField"],
[data-testid="stDialog"] [data-testid="stNumberInputContainer"], [class*="st-key-uc_"] [data-testid="stNumberInputContainer"],
[class*="st-key-asr_"] [data-testid="stTextInputRootElement"] {
  background: #fff !important; border: 1px solid #e3e8f0 !important; border-radius: 10px !important; }
[class*="st-key-asr_"] [data-testid="stTextInputRootElement"] { border-radius: 12px !important; height: 48px; }
[class*="st-key-uc_"] [data-testid="stTextInputRootElement"], [class*="st-key-uc_"] [data-testid="stSelectbox"] [role="group"],
[class*="st-key-uc_"] [data-testid="stDateInputField"], [data-testid="stDialog"] [data-testid="stTextInputRootElement"],
[data-testid="stDialog"] [data-testid="stSelectbox"] [role="group"], [data-testid="stDialog"] [data-testid="stDateInputField"] { min-height: 44px; }
[class*="st-key-uc_"] input, [data-testid="stDialog"] input, [class*="st-key-asr_"] input, [class*="st-key-uc_"] textarea, [data-testid="stDialog"] textarea { background-color: transparent !important; font-size: .78rem !important; }
[class*="st-key-asr_"] input { padding-left: 40px !important; }
[data-testid="stHeaderActionElements"], .u h1 a, .u h2 a, .u h3 a { display: none !important; }
@media (max-width: 640px) {
  [class*="st-key-uc_al_tbl"] .u-table th:nth-child(2), [class*="st-key-uc_al_tbl"] .u-table td:nth-child(2),
  [class*="st-key-uc_al_tbl"] .u-table th:nth-child(4), [class*="st-key-uc_al_tbl"] .u-table td:nth-child(4) { display: none; }
}
/* filter row of 4 selects must stay on one row on wide screens */
[class*="st-key-uc_ap_find"] [data-testid="stHorizontalBlock"] { flex-wrap: nowrap !important; }
[class*="st-key-uc_ap_find"] [data-testid="stColumn"] { min-width: 0 !important; }
@media (max-width: 1100px) { [class*="st-key-uc_ap_find"] [data-testid="stHorizontalBlock"] { flex-wrap: wrap !important; }
  [class*="st-key-uc_ap_find"] [data-testid="stColumn"] { flex: 1 1 calc(50% - 12px) !important; min-width: calc(50% - 12px) !important; } }
@media (max-width: 640px) { [class*="st-key-uc_ap_find"] [data-testid="stColumn"] { flex: 1 1 100% !important; min-width: 100% !important; } }
[class*="st-key-uc_"] [data-testid="stVerticalBlock"] { gap: 14px !important; }
[class*="st-key-uc_"] [class*="st-key-uchead_"] { margin-bottom: 4px; }
.st-key-uc_a_form_wrap { padding: 0 !important; border: none !important; box-shadow: none !important; background: transparent !important; }
/* the submit/cancel row */
[class*="st-key-afoot_"] { justify-content: flex-end !important; gap: 12px !important; width: 100% !important; }
[class*="st-key-afoot_"] [data-testid="stElementContainer"], [class*="st-key-afoot_"] [data-testid="stFormSubmitButton"] { width: auto !important; }
[data-testid="stFormSubmitButton"] button[kind="primaryFormSubmit"] { background: #2563eb !important; color: #fff !important; border: none !important; border-radius: 10px !important; min-height: 46px; padding: 0 22px; box-shadow: 0 8px 18px rgba(37,99,235,.28); }
[data-testid="stFormSubmitButton"] button[kind="primaryFormSubmit"] p { color: #fff !important; font-size: .8rem !important; font-weight: 700 !important; }
[data-testid="stFormSubmitButton"] button[kind="secondaryFormSubmit"] { background: #fff !important; border: 1px solid #e3e8f0 !important; border-radius: 10px !important; min-height: 46px; padding: 0 22px; box-shadow: none; }
[data-testid="stFormSubmitButton"] button[kind="secondaryFormSubmit"] p { color: #0b1530 !important; font-size: .8rem !important; font-weight: 700 !important; }
/* ---- stat tiles ---- */
.a-stats { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 24px; }
.a-stat { background: #fff; border: 1px solid #e8edf5; border-radius: 16px; padding: 22px 22px 20px 22px; box-shadow: 0 1px 3px rgba(15,23,42,.04); display: flex; align-items: center; gap: 18px; min-width: 0; }
.a-stat .tx { min-width: 0; flex: 1; }
.a-stat small { display: block; font-size: .7rem; color: #7b879c; } .a-stat b { display: block; font-size: 1.75rem; font-weight: 700; color: #0b1530; letter-spacing: -.02em; margin: 8px 0 7px 0; line-height: 1.05; }
.a-stat span.n { display: block; font-size: .62rem; color: #12a58b; }
.a-stat .blob { width: 52px; height: 52px; border-radius: 14px; display: flex; align-items: center; justify-content: center; flex-shrink: 0; }
.a-stat .blob i { width: 28px; height: 28px; border-radius: 50%; display: block; }
.a-stat .arr { color: #12a58b; align-self: flex-start; margin-top: 16px; display: flex; }
.a-stat.go-card:hover, .a-stat.link:hover { border-color: #cfdcf7; box-shadow: 0 8px 22px rgba(37,99,235,.1); }
.a-stat.link { cursor: pointer; transition: box-shadow .15s, border-color .15s; }
/* ---- section card header bits ---- */
.a-count { font-size: .6rem; color: #7b879c; background: #f4f6fa; border-radius: 8px; padding: 8px 12px; white-space: nowrap; }
.a-link { font-size: .64rem; font-weight: 600; color: #475569; background: #f4f6fa; border-radius: 8px; padding: 8px 12px; cursor: pointer; white-space: nowrap; }
.a-link:hover { background: #e9eef8; }
.a-hd { display: flex; justify-content: space-between; align-items: flex-start; gap: 12px; }
/* ---- table ---- */
.u .u-table th { font-size: .56rem; letter-spacing: .06em; padding: 14px 18px; } .u .u-table td { font-size: .74rem; padding: 20px 18px; }
.u .u-table td.r, .u .u-table th.r { text-align: right; }
.a-acts { display: inline-flex; gap: 8px; justify-content: flex-end; flex-wrap: nowrap; }
.a-btn { font-size: .64rem; font-weight: 600; border: 1px solid #e3e8f0; background: #fff; color: #475569; border-radius: 8px; padding: 8px 14px; white-space: nowrap; transition: background .15s; display: inline-block; }
.a-btn:hover { background: #f4f6fa; } .a-btn.ok { color: #059669; border-color: #bfe9d6; background: #f3fcf8; } .a-btn.ok:hover { background: #e3f8ee; }
.a-btn.bad { color: #dc2626; border-color: #f6d0d0; background: #fff; } .a-btn.bad:hover { background: #fff1f1; }
.a-btn.pri { color: #2748d8; border-color: #cfdcf7; }
.a-name { font-weight: 600; color: #0b1530; }
.u-pill.p-purple { background: #efeaff; color: #6d4aff; }
/* ---- charts ---- */
.a-bars { display: grid; grid-template-columns: repeat(6, minmax(0, 1fr)); align-items: end; height: 210px; border-bottom: 1px solid #e8edf5; margin-top: 18px; }
.a-bg { display: flex; flex-direction: column; align-items: center; justify-content: flex-end; height: 100%; }
.a-bg .rows { display: flex; align-items: flex-end; gap: 4px; height: 170px; }
.a-bg .rows i { width: 18px; border-radius: 4px 4px 0 0; display: block; }
.a-lbls { display: grid; grid-template-columns: repeat(6, minmax(0, 1fr)); text-align: center; font-size: .58rem; color: #98a2b3; padding-top: 8px; }
.a-leg { display: flex; gap: 18px; font-size: .58rem; color: #7b879c; align-items: center; flex-wrap: wrap; }
.a-leg span { display: inline-flex; align-items: center; gap: 6px; } .a-leg i { width: 8px; height: 8px; border-radius: 2px; display: inline-block; }
.a-rate { display: grid; grid-template-columns: repeat(6, minmax(0, 1fr)); gap: 12px; margin-top: 10px; }
.a-rate .col { display: flex; flex-direction: column; align-items: center; }
.a-rate .track { width: 40px; max-width: 100%; height: 146px; background: #f1f4fa; border-radius: 8px 8px 0 0; display: flex; align-items: flex-end; }
.a-rate .track i { width: 100%; border-radius: 6px 6px 0 0; background: linear-gradient(180deg, #5b8def, #2563eb); display: block; }
.a-rate b { font-size: .58rem; color: #0b1530; margin-top: 12px; } .a-rate span { font-size: .56rem; color: #98a2b3; margin-top: 4px; }
.a-rate-wrap { border-bottom: 1px solid #e8edf5; padding-bottom: 14px; }
.a-svg { width: 100%; height: auto; display: block; }
.a-foot3 { display: grid; grid-template-columns: repeat(3, 1fr); border-top: 1px solid #edf1f7; margin-top: 4px; padding-top: 18px; gap: 12px; }
.a-foot3 small { display: block; font-size: .5rem; letter-spacing: .06em; color: #8b96a8; } .a-foot3 b { display: block; font-size: 1.1rem; margin-top: 10px; color: #0b1530; font-weight: 600; }
.a-foot3 b.g { color: #10a37f; }
/* ---- overview lists ---- */
.a-grid2 { display: grid; grid-template-columns: minmax(0, 2fr) minmax(0, 1fr); gap: 24px; }
.a-att { display: flex; align-items: center; gap: 16px; padding: 16px 6px; border-bottom: 1px solid #edf1f7; cursor: pointer; border-radius: 10px; transition: background .12s; }
.a-att:last-child { border-bottom: none; } .a-att:hover { background: #f6f8fc; }
.a-att .cnt { width: 38px; height: 38px; border-radius: 10px; background: #eaf1ff; color: #2563eb; font-weight: 700; font-size: .78rem; display: flex; align-items: center; justify-content: center; flex-shrink: 0; }
.a-att .cnt.z { background: #f1f4f9; color: #98a2b3; }
.a-att b { display: block; font-size: .78rem; color: #0b1530; } .a-att span.s { display: block; font-size: .6rem; color: #98a2b3; margin-top: 4px; } .a-att .ch { margin-left: auto; color: #98a2b3; display: flex; }
.a-dept { display: grid; grid-template-columns: 170px minmax(0, 1fr) 36px 40px; align-items: center; gap: 14px; padding: 9px 0; cursor: pointer; border-radius: 8px; }
.a-dept:hover { background: #f6f8fc; }
.a-dept .nm { display: flex; align-items: center; gap: 10px; font-size: .72rem; font-weight: 600; color: #0b1530; } .a-dept .nm i { width: 10px; height: 10px; border-radius: 3px; display: inline-block; flex-shrink: 0; }
.a-dept .bar { height: 6px; border-radius: 6px; background: #eef1f6; overflow: hidden; } .a-dept .bar i { display: block; height: 100%; border-radius: 6px; }
.a-dept b { font-size: .74rem; text-align: right; color: #0b1530; } .a-dept span.p { font-size: .56rem; color: #b0b8c6; text-align: right; }
/* ---- projects ---- */
.a-pgrid { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 24px; }
.a-proj { background: #fff; border: 1px solid #e8edf5; border-radius: 18px; padding: 22px; display: flex; flex-direction: column; box-shadow: 0 1px 3px rgba(15,23,42,.04); min-width: 0; }
.a-proj.sel { border: 1.5px solid #3b82f6; box-shadow: 0 8px 26px rgba(37,99,235,.14); }
.a-proj .top { display: flex; justify-content: space-between; align-items: flex-start; }
.a-tile { width: 48px; height: 48px; border-radius: 14px; display: flex; align-items: center; justify-content: center; font-size: .66rem; font-weight: 800; flex-shrink: 0; }
.t-blue { background: #e8f0ff; color: #2563eb; } .t-amber { background: #fff3dc; color: #d97706; } .t-green { background: #e3f8ee; color: #10a37f; }
.a-st { font-size: .66rem; font-weight: 700; padding: 10px 14px; border-radius: 10px; display: inline-flex; align-items: center; gap: 6px; }
.a-st::before { content: ""; width: 5px; height: 5px; border-radius: 50%; background: currentColor; }
.u .a-pn { font-size: 1.02rem !important; font-weight: 500 !important; color: #0b1530 !important; margin-top: 18px !important; }
.u .a-pd { font-size: .66rem !important; color: #7f93b2 !important; margin-top: 12px !important; line-height: 1.6 !important; min-height: 44px; }
.a-prog { display: flex; justify-content: space-between; font-size: .56rem; color: #98a2b3; margin-top: 18px; } .a-prog b { color: #0b1530; font-size: .64rem; }
.a-pbar { height: 6px; border-radius: 6px; background: #eef1f6; margin-top: 10px; overflow: hidden; } .a-pbar i { display: block; height: 100%; border-radius: 6px; }
.a-team { font-size: .52rem; letter-spacing: .04em; color: #98a2b3; margin-top: 20px; }
.a-avs { display: flex; align-items: center; gap: 10px; margin-top: 12px; min-height: 36px; }
.a-avs .st { display: flex; } .a-avs .st i { width: 30px; height: 30px; border-radius: 50%; background: #e8f0ff; color: #2748d8; font-style: normal; font-size: .5rem; font-weight: 800; display: flex; align-items: center; justify-content: center; border: 2px solid #fff; margin-left: -6px; }
.a-avs .st i:first-child { margin-left: 0; } .a-avs span { font-size: .56rem; color: #475569; font-weight: 600; min-width: 0; }
.a-avs span.none { color: #98a2b3; font-weight: 500; }
.a-pf { display: flex; justify-content: space-between; align-items: center; border-top: 1px solid #edf1f7; margin-top: 18px; padding-top: 16px; }
.a-pf small { display: block; font-size: .46rem; letter-spacing: .06em; color: #98a2b3; } .a-pf b { display: block; font-size: .68rem; color: #0b1530; margin-top: 6px; }
.a-pf .a-btn { color: #2748d8; border-color: #dbe5fb; background: #fff; } .a-pf .a-btn.sel { background: #eaf1ff; }
.a-cand { background: #fff; border: 1px solid #e8edf5; border-radius: 18px; padding: 22px; box-shadow: 0 1px 3px rgba(15,23,42,.04); min-width: 0; }
.a-cand .hd { display: flex; align-items: center; gap: 16px; }
.a-cand .av { width: 50px; height: 50px; border-radius: 14px; background: linear-gradient(135deg, #3b82f6, #7c4dff); color: #fff; font-size: .78rem; font-weight: 800; display: flex; align-items: center; justify-content: center; flex-shrink: 0; }
.a-cand b.n { display: block; font-size: .88rem; font-weight: 600; color: #0b1530; } .a-cand span.m { display: block; font-size: .66rem; color: #98a2b3; margin-top: 5px; }
.a-cand .lb { font-size: .52rem; letter-spacing: .08em; color: #98a2b3; margin-top: 22px; }
.a-chips { display: flex; flex-wrap: wrap; gap: 8px; margin-top: 10px; }
.a-chips i { font-style: normal; font-size: .6rem; font-weight: 600; padding: 8px 12px; border-radius: 9px; background: #eef3ff; color: #1e3a8a; } .a-chips i.t { background: #f1ebff; color: #5b21b6; }
.a-add { display: block; text-align: center; border: 1px solid #dbe5fb; border-radius: 10px; padding: 14px 10px; font-size: .68rem; font-weight: 600; color: #2748d8; margin-top: 22px; background: #fff; transition: background .15s; }
.a-add:hover { background: #f3f7ff; } .a-add.on { background: #e8faf2; border-color: #bfe9d6; color: #0c8a62; }
.a-cgrid { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 24px; }
/* ---- holidays / announcements / reports rows ---- */
.a-row { display: flex; align-items: center; gap: 16px; padding: 16px 0; border-bottom: 1px solid #edf1f7; } .a-row:last-child { border-bottom: none; }
.a-row .mid { flex: 1; min-width: 0; } .a-row b.t { display: block; font-size: .78rem; color: #0b1530; font-weight: 600; } .a-row span.s { display: block; font-size: .62rem; color: #98a2b3; margin-top: 5px; }
.a-hdate { width: 50px; height: 50px; border-radius: 12px; background: #eaf1ff; color: #2563eb; display: flex; flex-direction: column; align-items: center; justify-content: center; flex-shrink: 0; }
.a-hdate b { font-size: .95rem; line-height: 1; } .a-hdate span { font-size: .46rem; font-weight: 800; margin-top: 3px; letter-spacing: .04em; }
.a-rtile { width: 42px; height: 42px; border-radius: 12px; background: #eaf1ff; color: #2563eb; font-weight: 800; font-size: .76rem; display: flex; align-items: center; justify-content: center; flex-shrink: 0; }
.a-row .gen { font-size: .58rem; color: #98a2b3; white-space: nowrap; margin-right: 90px; }
.a-ann { padding: 18px 0; border-bottom: 1px solid #edf1f7; } .a-ann:last-child { border-bottom: none; }
.a-ann .h { display: flex; align-items: center; gap: 10px; flex-wrap: wrap; } .a-ann .h em { font-style: normal; font-size: .58rem; color: #98a2b3; margin-left: auto; }
.a-ann b.t { display: block; font-size: .86rem; margin-top: 10px; color: #0b1530; font-weight: 600; } .a-ann p.b { font-size: .7rem !important; color: #6b7a90 !important; margin-top: 8px !important; line-height: 1.55 !important; }
.a-empty { text-align: center; color: #98a2b3; font-size: .72rem; padding: 90px 0 60px 0; }
.a-split { display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 1.2fr); gap: 24px; align-items: start; }
.a-split.hol { grid-template-columns: minmax(0, 0.9fr) minmax(0, 1.6fr); }
/* ---- chat (admin assistant) ---- */
.st-key-uc_a_chat { padding: 0 !important; overflow: hidden; max-width: 1126px; margin: 0 auto; width: 100%; }
.a-chead { display: flex; align-items: center; gap: 14px; padding: 18px 22px; border-bottom: 1px solid #edf1f7; }
.a-chead .ai { width: 48px; height: 48px; border-radius: 14px; background: linear-gradient(135deg, #4f6bf0, #7c4dff); color: #fff; font-weight: 800; font-size: .7rem; display: flex; align-items: center; justify-content: center; }
.a-chead b { display: block; font-size: .8rem; color: #0b1530; } .a-chead span { display: block; font-size: .58rem; color: #98a2b3; margin-top: 4px; }
.a-msgs { padding: 26px 26px 14px 26px; display: flex; flex-direction: column; gap: 14px; min-height: 340px; background: #fafbff; }
.a-msg { max-width: 640px; background: #fff; border: 1px solid #e8edf5; border-radius: 14px; padding: 15px 20px; font-size: .74rem; color: #1e293b; line-height: 1.55; box-shadow: 0 1px 3px rgba(15,23,42,.04); }
.a-msg.me { align-self: flex-end; background: #2563eb; border-color: #2563eb; color: #fff; }
.st-key-a_chips { padding: 8px 22px 16px 22px; background: #fafbff; } .st-key-a_chips { gap: 10px !important; flex-wrap: wrap; }
.st-key-a_form { padding: 16px 22px 22px 22px; border-top: 1px solid #edf1f7; }
.st-key-a_form form { border: none !important; padding: 0 !important; }
.st-key-a_form input { font-size: .78rem; height: 48px; }
.st-key-a_form div[data-baseweb="input"] { border: 1px solid #e3e8f0 !important; border-radius: 12px !important; background: #fff !important; }
.st-key-a_form button { background: #2563eb !important; border: none !important; color: #fff !important; min-height: 48px; border-radius: 12px !important; }
.st-key-a_form button p { color: #fff !important; font-size: .8rem !important; font-weight: 700 !important; }
/* ---- responsive ---- */
@media (max-width: 1280px) { .a-stats { grid-template-columns: repeat(2, minmax(0, 1fr)); } .a-pgrid, .a-cgrid { grid-template-columns: repeat(2, minmax(0, 1fr)); } }
@media (max-width: 1100px) { .a-grid2, .a-split, .a-split.hol { grid-template-columns: minmax(0, 1fr); } }
@media (max-width: 900px) {
  [class*="st-key-asr_"] { width: 100% !important; flex: 1 1 100% !important; }
  [class*="st-key-atb_"] { margin-left: 0 !important; }
  .u .a-title { font-size: 1.8rem !important; } .a-date { min-width: 0; }
  .a-row .gen { display: none; } .a-dept { grid-template-columns: 130px minmax(0, 1fr) 30px; } .a-dept span.p { display: none; }
  .a-foot3 b { font-size: .95rem; }
}
@media (max-width: 700px) { .a-pgrid, .a-cgrid { grid-template-columns: minmax(0, 1fr); } }
@media (max-width: 640px) {
  .a-stats { grid-template-columns: minmax(0, 1fr); gap: 14px; } .a-stat b { font-size: 1.5rem; }
  .a-row { flex-wrap: wrap; } .a-row .a-acts { width: 100%; padding-left: 0; }
  .a-bg .rows i { width: 9px; } .a-rate .track { width: 26px; }
  .a-dept { grid-template-columns: 1fr 34px; } .a-dept .bar { grid-column: 1 / -1; grid-row: 2; } .a-dept .nm { grid-column: 1; }
  .a-msgs { padding: 16px; } .a-msg { max-width: 92%; }
  .a-foot3 { grid-template-columns: minmax(0, 1fr); }
}
</style>
"""


def _nav_css() -> str:
    rules = []
    for _, slug, ic in ADMIN_NAV:
        off, on = _data_uri(ic, "#aebfdc"), _data_uri(ic, "#ffffff")
        rules.append(f'.st-key-nav_{slug} button::before {{ background-image: url("{off}"); }}')
        rules.append(f'.st-key-nav_{slug}__act button::before {{ background-image: url("{on}"); }}')
    n = store.pending_leave()
    if n:
        badge = (f'content: "{n}"; min-width: 22px; height: 22px; padding: 0 6px; border-radius: 11px; background: #f59e0b; color: #fff; '
                 'font-size: .68rem; font-weight: 800; display: flex; align-items: center; justify-content: center; box-sizing: border-box;')
        rules.append(f'.st-key-nav_leave button::after, .st-key-nav_leave__act button::after {{ {badge} }}')
    return "\n".join(rules)


# ======================================================================================
# JavaScript (runs from a tiny iframe, binds once on the parent window)
# ======================================================================================
ADMIN_JS = """<script>
(function () {
  var d = window.parent.document, w = window.parent;
  d.body.setAttribute('data-ph', 'admin');
  if (w.__phAd) return; w.__phAd = true;
  var pref = null; try { pref = w.sessionStorage.getItem('ph-sb'); } catch (e) {}
  if (pref === 'closed' || (pref === null && w.innerWidth <= 900)) d.body.classList.add('ph-sb-closed');
  if (pref === 'open' && w.innerWidth > 900) d.body.classList.remove('ph-sb-closed');
  try { if (w.sessionStorage.getItem('ph-notif') === 'read') d.body.classList.add('ph-notif-read'); } catch (e) {}
  var lastNarrow = w.innerWidth <= 900;
  w.addEventListener('resize', function () {
    if (d.body.getAttribute('data-ph') !== 'admin') return;
    var n = w.innerWidth <= 900; if (n !== lastNarrow) { lastNarrow = n; d.body.classList.toggle('ph-sb-closed', n); }
  });
  function closeDD() { d.querySelectorAll('.tb-dd.open').forEach(function (x) { x.classList.remove('open'); }); }
  d.addEventListener('keydown', function (e) { if (e.key === 'Escape' && d.body.getAttribute('data-ph') === 'admin') closeDD(); });
  function press(sel) { var b = d.querySelector(sel); if (b) { b.click(); return true; } return false; }
  d.addEventListener('click', function (e) {
    if (d.body.getAttribute('data-ph') !== 'admin') return;
    var t = e.target; if (!t || !t.closest) return;
    var narrow = w.innerWidth <= 900, closed = d.body.classList.contains('ph-sb-closed');
    if (narrow && t.closest('[data-testid="stSidebar"] button')) d.body.classList.add('ph-sb-closed');
    if (narrow && !closed && !t.closest('[data-testid="stSidebar"]') && !t.closest('.ph-sb-tg')) { d.body.classList.add('ph-sb-closed'); }
    var trig = t.closest('.tb-trig');
    if (trig) { var dd = trig.closest('.tb-dd'), was = dd.classList.contains('open'); closeDD(); if (!was) dd.classList.add('open'); return; }
    if (t.closest('.tb-mark')) { d.body.classList.add('ph-notif-read'); try { w.sessionStorage.setItem('ph-notif', 'read'); } catch (e2) {} return; }
    var a = t.closest('.aact');
    if (a) { var m = /aact-([A-Za-z0-9_]+)/.exec(a.className); if (m) { closeDD(); press('.st-key-act_' + m[1] + ' button'); } return; }
    var g = t.closest('.ago');
    if (g) {
      var m2 = /go-([a-z]+)/.exec(g.className), key = m2 && m2[1]; closeDD();
      if (key === 'logout') { press('[class*="st-key-side_logout"] button'); return; }
      if (key) press('[class*="st-key-nav_' + key + '"] button');
      return;
    }
    if (!t.closest('.tb-panel')) closeDD();
    if (t.closest('.ph-sb-tg')) {
      var c = d.body.classList.toggle('ph-sb-closed');
      try { w.sessionStorage.setItem('ph-sb', c ? 'closed' : 'open'); } catch (e3) {}
    }
  }, true);
})();
</script>"""


# ======================================================================================
# Shell
# ======================================================================================
def _notifs() -> list:
    a = store.attention()
    items = []
    plural = lambda n: "" if n == 1 else "s"  # noqa: E731
    if a["leave"]:
        items.append((f'{a["leave"]} leave request{plural(a["leave"])} awaiting approval', "Review and approve in Leave Requests", "", "calendar", "#fff4dd", "#d97706", "leave", True))
    if a["accounts"]:
        items.append((f'{a["accounts"]} account{plural(a["accounts"])} awaiting approval', "Approve sign-ins in Employees", "", "users", "#e6f8ef", "#059669", "employees", True))
    if a["timesheet"]:
        items.append((f'{a["timesheet"]} missing check-out{plural(a["timesheet"])}', "Attendance records need correction", "", "clock", "#e8f1ff", "#2563eb", "attendance", True))
    if a["payroll"]:
        items.append((f'{a["payroll"]} unpaid payroll record{plural(a["payroll"])}', "Mark as paid in Payroll", "", "card", "#f1eaff", "#7c3aed", "payroll", False))
    return items


def _nav(page: str) -> None:
    """Sidebar navigation: opening a module from the sidebar starts without the overview's department filter."""
    st.session_state.pop("emp_f_dept", None)
    go_to(page)


def render_admin_shell(active: str) -> None:
    name = admin_name()
    initials = "".join(p[0] for p in name.split()[:2]).upper()
    st.markdown(compact(SHELL_CSS) + "\n" + compact(ADMIN_CSS) + "\n<style>\n" + _nav_css() + "\n</style>", unsafe_allow_html=True)

    notifs = _notifs()
    notif_html = "".join(
        f'<div class="tb-n ago go-{g} {"unread" if u else ""}"><div class="tb-n-ic" style="background:{bg};color:{fg}">{_svg(ic, 18)}</div>'
        f'<div><b>{esc(t)}</b><span>{esc(sub)}</span><em>{esc(when)}</em></div></div>' for t, sub, when, ic, bg, fg, g, u in notifs
    ) or '<div class="tb-n"><div><b>You are all caught up</b><span>No items need your attention.</span></div></div>'
    dot = "<i></i>" if any(n[-1] for n in notifs) else ""
    help_items = [("Ask the HR assistant", "Navigate HR operations with AI", "sparkles", "#f1eaff", "#7c3aed", "ai"),
                  ("Review leave requests", "Approve or reject time-off", "calendar", "#e6f8ef", "#059669", "leave"),
                  ("Run payroll", "Process salary and payslips", "card", "#e8f1ff", "#2563eb", "payroll")]
    help_html = "".join(
        f'<div class="tb-l ago go-{g}"><div class="tb-n-ic" style="background:{bg};color:{fg}">{_svg(ic, 18)}</div><div><b>{esc(t)}</b><span>{esc(sub)}</span></div></div>'
        for t, sub, ic, bg, fg, g in help_items)
    st.markdown(compact(f"""
    <span class="ab-edge ph-sb-tg" title="Collapse sidebar">{_svg("chevl", 18)}</span>
    <div class="tb ab-tb"><span class="tb-menu ph-sb-tg" title="Open menu">{_svg("menu", 22)}</span>
    <div class="ab-crumb"><span class="root">PeopleHub</span><i>/</i><b>{esc(active)}</b></div>
    <div class="ab-right">
      <div class="tb-dd" data-dd="help"><span class="tb-ib tb-trig" title="Help">{_svg("help", 22)}</span>
        <div class="tb-panel"><div class="tb-ph"><b>Help &amp; support</b></div>{help_html}</div></div>
      <div class="tb-dd" data-dd="bell"><span class="tb-ib tb-trig" title="Notifications">{_svg("bell", 22)}{dot}</span>
        <div class="tb-panel"><div class="tb-ph"><b>Notifications</b><span class="tb-mark">Mark all as read</span></div>{notif_html}
        <div class="tb-pf ago go-overview">Open overview</div></div></div>
      <span class="ab-so ago go-logout">Sign out</span>
      <div class="tb-dd" data-dd="user"><div class="tb-trig tb-usr"><span class="tb-ava">{esc(initials)}</span></div>
        <div class="tb-panel tb-panel-u"><div class="tb-ph tb-ph-u"><span class="tb-ava">{esc(initials)}</span><div><b>{esc(name)}</b><span>HR / Admin</span></div></div>
        <div class="tb-l ago go-employees"><div class="tb-n-ic" style="background:#eef2ff;color:#4338ca">{_svg("users", 18)}</div><div><b>Employee directory</b><span>People and roles</span></div></div>
        <div class="tb-l ago go-announcements"><div class="tb-n-ic" style="background:#f1eaff;color:#7c3aed">{_svg("megaphone", 18)}</div><div><b>Announcements</b><span>Publish company updates</span></div></div>
        <div class="tb-l tb-out ago go-logout"><div class="tb-n-ic" style="background:#fee9e9;color:#dc2626">{_svg("logout", 18)}</div><div><b>Sign out</b></div></div></div></div>
    </div></div>
    """), unsafe_allow_html=True)

    with st.sidebar:
        st.markdown(compact("""
        <div class="sb-brand"><div class="sb-logo"><svg width="32" height="32" viewBox="0 0 28 28" fill="none">
        <rect x="4.5" y="9" width="4.6" height="14" rx="2.3" fill="#fff" transform="rotate(-10 6.8 16)"/>
        <rect x="11.7" y="4.5" width="4.6" height="19" rx="2.3" fill="#fff"/>
        <rect x="18.9" y="8" width="4.6" height="15" rx="2.3" fill="#fff" transform="rotate(10 21.2 15.5)"/></svg></div>
        <div><div class="sb-name">PeopleHub</div><div class="sb-tag ab">ADMIN CONSOLE</div></div></div>
        <div class="sb-label">MANAGEMENT</div>
        """), unsafe_allow_html=True)
        for page, slug, _ in ADMIN_NAV:
            st.button(page, key=f"nav_{slug}" + ("__act" if page == active else ""), use_container_width=True, on_click=_nav, args=(page,))
        st.button("Sign out", key="side_logout", on_click=logout)
        st.markdown(compact(f"""
        <div class="ab-user"><div class="av">{esc(initials)}</div><div><b>{esc(name)}</b><span class="r">HR / Admin</span></div></div>
        """), unsafe_allow_html=True)

    st.iframe(ADMIN_JS, height=1)


# ======================================================================================
# Page building blocks
# ======================================================================================
def admin_head(title: str, subtitle: str, eyebrow: str = "HR & ADMINISTRATION") -> None:
    inject_css(PAGE_CSS)
    now = datetime.now()
    with st.container(horizontal=True, key="uhead_adm", vertical_alignment="top"):
        st.markdown(compact(
            f'<div class="u"><div class="a-eye">{esc(eyebrow)}</div><h1 class="a-title">{esc(title)}</h1><p class="a-sub">{esc(subtitle)}</p></div>'
        ), unsafe_allow_html=True)
        st.markdown(compact(
            f'<div class="u"><div class="a-date"><b>{now:%A, %B} {now.day}</b><span>{now:%I:%M %p} · Admin workspace</span></div></div>'
        ), unsafe_allow_html=True)


def toolbar(prefix: str, placeholder: str):
    """Search box (left) + a horizontal container for the buttons (right). Returns (query, container)."""
    with st.container(horizontal=True, key=f"uhead_tb_{prefix}", vertical_alignment="center"):
        q = st.text_input(placeholder, key=f"asr_{prefix}", placeholder=placeholder, label_visibility="collapsed")
        right = st.container(horizontal=True, key=f"atb_{prefix}", vertical_alignment="center")
    return (q or "").strip().lower(), right


def stat_tiles(items) -> str:
    """items: (label, value, note). Plain tiles used on Employees / Attendance."""
    cells = "".join(f'<div class="a-stat"><div class="tx"><small>{esc(l)}</small><b>{esc(str(v))}</b><span class="n">{esc(n)}</span></div></div>' for l, v, n in items)
    return compact(f'<div class="u"><div class="a-stats">{cells}</div></div>')


def acts():
    """Context manager holding the hidden bridge buttons (one `with acts():` per page)."""
    return st.container(key="acts")


def act(key: str, fn, *args) -> None:
    st.button("·", key=f"act_{key}", on_click=guarded(fn), args=args)


def abtn(key: str, label: str, tone: str = "") -> str:
    return f'<span class="a-btn {tone} aact aact-{key}">{esc(label)}</span>'


def open_dialog(name: str, ident=None) -> None:
    st.session_state["dlg"] = (name, ident)


def run_dialogs(handlers: dict) -> None:
    d = st.session_state.pop("dlg", None)
    if d and d[0] in handlers:
        handlers[d[0]](d[1])


def initials(name: str) -> str:
    return "".join(p[0] for p in name.split()[:2]).upper()


def _csv_safe(value):
    """Keep spreadsheets from running text that starts like a formula."""
    return "'" + value if isinstance(value, str) and value[:1] in ("=", "+", "-", "@", "\t", "\r") else value


def csv_text(headers, rows) -> str:
    buf = io.StringIO()
    wr = csv.writer(buf)
    wr.writerow(headers)
    wr.writerows([[_csv_safe(v) for v in row] for row in rows])
    return buf.getvalue()
