"""
Employee dashboard: greeting, stat cards, today's attendance, calendar, trend, leave requests,
quick access, announcements. The sidebar / top bar / floating AI button belong to the app shell.
"""
import calendar
from datetime import date, datetime

import streamlit as st

from services.api_client import guarded
from utils import me
from utils.store import announcements, fmt_range
from utils.ui import compact, esc, icon, trend_metrics, trend_svg

SHIFT_HOURS = 8
DOTS = {"present": "present", "late": "late", "half_day": "late", "absent": "absent", "holiday": "holiday", "on_leave": "holiday"}
LEAVE_ICONS = {"annual": "send", "work": "clock", "sick": "calendar"}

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
def header_and_stats(now: datetime, name: str, checkin: datetime | None) -> str:
    greet = "Good morning" if now.hour < 12 else "Good afternoon" if now.hour < 17 else "Good evening"
    att_val, att_note = ("Present", f"Checked in at {checkin:%I:%M %p}") if checkin else ("Not yet", "You haven't checked in today")

    balances = me.leave_balances()
    annual = next((b for b in balances if b["type"].lower().startswith("annual")), balances[0] if balances else None)
    if annual:
        leave_val, leave_note = f'{annual["remaining"]} Days', f'{annual["type"]} · of {annual["total"]}'
        pct = annual["remaining"] / annual["total"] * 100 if annual["total"] else 0
    else:
        leave_val, leave_note, pct = "—", "No leave types set up", 0

    nxt = me.next_holiday()
    if nxt:
        n = (nxt[0] - now.date()).days
        hol_val = f"{nxt[0]:%b} {nxt[0].day}, {nxt[0].year}"
        hol_note = f'{nxt[1]} · {"Today" if n == 0 else "Tomorrow" if n == 1 else f"In {n} days"}'
    else:
        hol_val, hol_note = "—", "No upcoming holidays"
    paid = next((p for p in me.payroll() if p["status"] == "Paid"), None)
    pay_val, pay_note = (f'{paid["month"][:3]} {paid["year"]}', "Latest payslip is ready") if paid else ("—", "No payslips yet")

    def stat(slug, tone, ic, label, value, note, extra=""):
        return (f'<div class="pd-card pd-stat go go-{slug}"><div class="pd-ico c-{tone}" style="width:52px;height:52px">{icon(ic, 24)}</div>'
                f'<div class="pd-stat-body"><div class="pd-stat-label">{label}</div><div class="pd-stat-value">{esc(value)}</div>'
                f'<div class="pd-stat-note">{esc(note)}</div></div><div class="pd-stat-go">{icon("chev", 16)}</div>{extra}</div>')

    return compact(f"""
    <div class="pd">
    <div class="pd-top">
    <div>
    <div class="pd-eyebrow">EMPLOYEE DASHBOARD</div>
    <h1 class="pd-hello">{greet}, {esc(name)}! 👋</h1>
    <p class="pd-hello-sub">Here's what's happening with your HR today.</p>
    </div>
    <div class="pd-date">
    <div class="pd-datebox"><b>{now.day}</b><span>{now:%b}</span></div>
    <div><div class="pd-date-main">{now:%A, %B} {now.day}</div><div class="pd-date-sub">{now:%I:%M %p}</div></div>
    </div>
    </div>
    <div class="pd-stats">
    {stat("attendance", "green", "check", "ATTENDANCE", att_val, att_note)}
    {stat("leave", "purple", "send", "LEAVE BALANCE", leave_val, leave_note, f'<div class="pd-bar" style="width:{pct:.0f}%"></div>')}
    {stat("holidays", "amber", "calendar", "NEXT HOLIDAY", hol_val, hol_note)}
    {stat("payroll", "blue", "file", "MY PAYSLIP", pay_val, pay_note)}
    </div>
    </div>
    """)


def attendance_card(now: datetime, checkin: datetime | None, checkout: datetime | None):
    working = checkin is not None and checkout is None
    state = "in" if working else "done" if checkout else "notin"

    with st.container(key=f"pc_att_{state}"):
        if checkin:
            end = checkout or now
            hrs = max((end - checkin).total_seconds() / 3600, 0)
            pct = min(hrs / SHIFT_HOURS * 100, 100)
            status_chip = "Checked in" if working else "Shift completed"
            wk_label = "In progress" if working else "Completed"
            wk_note = "Shift tracking active" if working else f"Total {hrs:.1f} hrs worked"
            in_val, in_note = f"{checkin:%I:%M %p}", "Recorded"
            out_val, out_note = (f"{checkout:%I:%M %p}", "Recorded") if checkout else ("— —", "Pending")
        else:
            pct, status_chip, wk_label, wk_note = 0, "Not checked in", "Not started", "Check in to start tracking"
            in_val, in_note, out_val, out_note = "— —", "Not yet", "— —", "Pending"

        st.markdown(compact(f"""
        <div class="pd">
        <div class="pd-att-head"><div><div class="pd-att-title">TODAY'S ATTENDANCE</div><div class="pd-att-date">{now:%A, %b} {now.day}</div></div>
        <span class="pd-chip">{status_chip}</span></div>
        <div class="pd-shift"><div class="pd-shift-l">{icon("clock", 16)} Working day</div><span class="pd-chip">{SHIFT_HOURS} hours</span></div>
        <div class="pd-time"><small>CURRENT TIME</small><b>{now:%I:%M %p}</b></div>
        <div class="pd-io">
        <div class="pd-iob"><small>CHECK IN</small><b>{in_val}</b><span>{in_note}</span></div>
        <div class="pd-iob"><small>CHECK OUT</small><b>{out_val}</b><span>{out_note}</span></div>
        </div>
        </div>
        """), unsafe_allow_html=True)

        if not checkin:
            st.button("Check In Now  →", key="btn_checkin", use_container_width=True, on_click=guarded(me.check_in))
        elif working:
            st.button("Check Out Now  ←", key="btn_checkout", use_container_width=True, on_click=guarded(me.check_out))

        st.markdown(compact(f"""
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
    statuses = {day.day: d["status"] for day, d in me.month_days(year, month).items()}
    counts = me.counts(me.month_days(year, month))

    cells = "".join(f'<div class="pd-dow">{d}</div>' for d in ("Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"))
    cal = calendar.Calendar(firstweekday=6)
    for dt in cal.itermonthdates(year, month):
        if dt.month != month:
            cells += f'<div class="pd-day dim">{dt.day}<i class="none"></i></div>'
            continue
        st_ = statuses.get(dt.day)
        dot = f'<i class="dot-{DOTS[st_]}"></i>' if st_ else '<i class="none"></i>'
        cls = "pd-day today" if dt == today else "pd-day"
        cells += f'<div class="{cls}">{dt.day}{dot}</div>'

    with st.container(key="pc_cal"):
        with st.container(horizontal=True, key="cal_head", horizontal_alignment="distribute"):
            st.markdown(compact("""
            <div class="pd"><h3 class="pd-ctitle">Attendance overview</h3><p class="pd-csub">Your activity by month</p></div>
            """), unsafe_allow_html=True)
            with st.container(horizontal=True, key="cal_nav", vertical_alignment="center"):
                st.button("‹", key="cal_prev",
                          on_click=lambda: st.session_state.update(cal_offset=st.session_state.cal_offset - 1))
                st.markdown(f"{calendar.month_name[month]} {year}")
                st.button("›", key="cal_next",
                          on_click=lambda: st.session_state.update(cal_offset=st.session_state.cal_offset + 1))
        st.markdown(compact(f"""
        <div class="pd"><div class="pd-cal">{cells}</div>
        <div class="pd-legend">
        <span><i style="background:#10b981"></i>Present <b>{counts["present"]}</b></span>
        <span><i style="background:#f59e0b"></i>Late <b>{counts["late"]}</b></span>
        <span><i style="background:#ef4444"></i>Absent <b>{counts["absent"]}</b></span>
        <span><i style="background:#7c4dff"></i>Holiday / leave <b>{counts["holiday"] + counts["on_leave"]}</b></span>
        </div></div>
        """), unsafe_allow_html=True)


def lower_sections() -> str:
    leave_rows = "".join(
        f'<div class="pd-lr go go-leave"><div class="pd-ico">{icon(next((v for k, v in LEAVE_ICONS.items() if r["type"].lower().startswith(k)), "file"), 18)}</div>'
        f'<div><div class="pd-lr-t">{esc(r["type"])}</div><div class="pd-lr-s">{esc(fmt_range(r))}</div></div>'
        f'<span class="pd-pill pill-{r["status"].lower()}">{r["status"]}</span></div>'
        for r in me.leave_requests()[:3]
    ) or '<div class="pd-csub">You have no leave requests yet.</div>'
    quick = [("Apply Leave", "calendar", "c-purple", "leave"), ("View Payslip", "file", "c-blue", "payroll"),
             ("Update Profile", "user", "c-teal", "cv"), ("My Skills & CV", "award", "c-amber", "cv")]
    quick_html = "".join(
        f'<div class="pd-qt go go-{g}"><div class="pd-ico {c}">{icon(i, 20)}</div><div class="pd-qt-t">{esc(t)}</div>'
        f'<span class="go">{icon("chev", 16)}</span></div>'
        for t, i, c, g in quick
    )
    news = announcements()
    if news:
        a = news[0]
        ann = (f'<span class="pd-tag">{esc(a["cat"].upper())}</span><div class="pd-ann-t">{esc(a["title"])}</div>'
               f'<div class="pd-ann-b">{esc(a["body"])}</div><div class="pd-ann-m">{a["date"]:%B} {a["date"].day}, {a["date"].year}</div>')
    else:
        ann = '<div class="pd-ann-b">No announcements right now.</div>'
    T = me.trend()
    chart = trend_svg(T) + trend_metrics(T, "pd") if T["values"] else '<p class="pd-csub">No attendance recorded yet.</p>'
    return compact(f"""
    <div class="pd">
    <div class="pd-grid2">
    <div class="pd-card">
    <div class="pd-head"><div><h3 class="pd-ctitle">Attendance trend</h3><p class="pd-csub">Monthly attendance rate vs {T["target"]}% target</p></div>
    <div class="pd-legend2"><span><i class="d"></i>Attendance %</span><span><i class="l"></i>Target {T["target"]}%</span></div></div>
    {chart}</div>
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
    <div class="pd-ann go go-announcements"><div class="pd-ico c-purple">{icon("megaphone", 22)}</div><div>{ann}</div></div>
    </div>
    <div class="pd-ai go go-ai"><div class="pd-ai-ic">{icon("sparkles", 40, "#fff", 1.6)}</div>
    <div><small>PEOPLEHUB AI</small><h3 class="pd-ai-t">Your HR questions, answered instantly.</h3>
    <p class="pd-ai-s">Get help with policies, leave, payroll and more.</p>
    <span class="pd-ai-btn go go-ai">Start a conversation {icon("chev", 14)}</span></div></div>
    </div>
    </div>
    """)


def render_employee_dashboard():
    now = datetime.now()
    checkin, checkout = me.today_punch()

    st.markdown(CSS, unsafe_allow_html=True)
    st.markdown(header_and_stats(now, me.profile()["first"], checkin), unsafe_allow_html=True)

    st.markdown('<div style="height:0"></div>', unsafe_allow_html=True)
    left, right = st.columns([43, 57], gap="medium")
    with left:
        attendance_card(now, checkin, checkout)
    with right:
        calendar_card(now.date())

    st.markdown(lower_sections(), unsafe_allow_html=True)
