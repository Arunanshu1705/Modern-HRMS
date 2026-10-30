"""
AI Assistant: full page (render_ai_assistant) and the floating chat widget (render_chat_widget).

The widget is meant to be called once from the app shell, after the page content, so the
round button + popup appear on every page. Both share st.session_state.chat.
Replies are rule-based demo answers - swap `answer()` for a real LLM / API call.
"""
from datetime import date, datetime

import streamlit as st

from utils import store
from utils.ui import HOLIDAYS, compact, ensure_state, esc, go_to, icon, inject_css, page_head

GREETING = "Hi John! I'm your PeopleHub assistant. How can I help you today?"
CHIPS = [("Show my leave balance", "leave balance"), ("Where is my payslip?", "payslip"),
         ("Open attendance", "attendance"), ("Upcoming holidays", "holidays")]
SUGGESTED = [("Apply for leave", "Leave"), ("View my payslip", "Payroll"), ("Check attendance", "Attendance")]

EXTRA_CSS = """
<style>
.ai-side { background: linear-gradient(160deg, #2d3a9e 0%, #4a3fc0 55%, #5b3aa8 100%); border-radius: 18px; padding: 34px 32px; color: #fff; text-align: center;
  min-height: 380px; box-shadow: 0 12px 28px rgba(80,70,200,.25); }
.ai-side .ib { width: 80px; height: 80px; border-radius: 22px; margin: 0 auto; background: rgba(255,255,255,.14); border: 1px solid rgba(255,255,255,.25); display: flex; align-items: center; justify-content: center; }
.ai-side h3 { font-size: 1.4rem !important; font-weight: 500 !important; color: #fff !important; margin-top: 22px !important; letter-spacing: -.02em; }
.ai-online { display: inline-flex; align-items: center; gap: 7px; background: #e3f8ee; color: #0e9f6e; font-size: .56rem; font-weight: 800; padding: 6px 12px; border-radius: 999px; margin-top: 16px; }
.ai-online::before { content: ""; width: 6px; height: 6px; border-radius: 50%; background: #10b981; }
.ai-side p { font-size: .7rem !important; line-height: 1.7 !important; color: rgba(255,255,255,.85) !important; margin-top: 24px !important; }
.ai-priv { display: flex; align-items: center; gap: 14px; text-align: left; margin-top: 34px; background: rgba(255,255,255,.1); border: 1px solid rgba(255,255,255,.18); border-radius: 12px; padding: 14px 16px; }
.ai-priv b { display: block; font-size: .66rem; } .ai-priv span { display: block; font-size: .56rem; color: rgba(255,255,255,.75); margin-top: 4px; }

.ai-head { display: flex; align-items: center; gap: 14px; padding: 18px 24px; border-bottom: 1px solid #edf1f7; }
.ai-ava { width: 48px; height: 48px; border-radius: 14px; background: linear-gradient(135deg, #4f5bd5, #7c4dff); color: #fff; display: flex; align-items: center; justify-content: center; flex-shrink: 0; }
.ai-ht { font-size: .86rem; font-weight: 700; color: #0b1530; } .ai-hs { font-size: .6rem; color: #7b879c; margin-top: 4px; display: flex; align-items: center; gap: 5px; }
.ai-hs i { width: 6px; height: 6px; border-radius: 50%; background: #10b981; display: inline-block; }
.ai-msgs { padding: 24px; display: flex; flex-direction: column; gap: 14px; min-height: 380px; }
.ai-row { display: flex; gap: 12px; align-items: flex-start; }
.ai-row.me { justify-content: flex-end; }
.ai-mini { width: 36px; height: 36px; border-radius: 10px; background: #eef0ff; color: #5b5bd6; display: flex; align-items: center; justify-content: center; flex-shrink: 0; }
.ai-b { max-width: 520px; background: #fff; border: 1px solid #e8edf5; border-radius: 12px; padding: 14px 18px; font-size: .72rem; color: #1e293b; line-height: 1.55; box-shadow: 0 1px 3px rgba(15,23,42,.04); }
.ai-row.me .ai-b { background: #2563eb; color: #fff; border-color: #2563eb; }

/* chip buttons + send form */
[class*="st-key-ubc_"] button { border: 1px solid #cfd9f2 !important; background: #fff !important; border-radius: 999px !important; min-height: 34px; padding: 0 16px !important; color: #2748d8 !important; box-shadow: none; }
[class*="st-key-ubc_"] button p { font-size: .64rem !important; font-weight: 600 !important; color: #2748d8 !important; }
.st-key-ai_chips, .st-key-pop_chips { padding: 0 24px 0 72px; }
.st-key-ai_form, .st-key-pop_form { padding: 16px 24px 24px 24px; }
[class*="st-key-ai_form"] form, [class*="st-key-pop_form"] form { border: none !important; padding: 0 !important; }
[class*="st-key-ai_form"] input, [class*="st-key-pop_form"] input { font-size: .76rem; height: 48px; }
[class*="st-key-ai_form"] div[data-baseweb="input"], [class*="st-key-pop_form"] div[data-baseweb="input"] { border: 1px solid #e3e8f0 !important; border-radius: 12px !important; background: #fff !important; }
[data-testid="stFormSubmitButton"] button[kind="primaryFormSubmit"], .st-key-ai_form button, .st-key-pop_form button { background: #2563eb !important; border: none !important; color: #fff !important; min-height: 48px; border-radius: 12px !important; }
.st-key-ai_form button p, .st-key-pop_form button p { color: #fff !important; font-size: 1rem !important; }

/* floating widget */
.st-key-chat_fab { position: fixed !important; right: 40px; bottom: 36px; z-index: 100002; width: 60px !important; }
.st-key-chat_fab button { width: 60px; height: 60px; border-radius: 18px !important; border: none !important; color: #fff !important; font-size: 1.5rem;
  background: linear-gradient(135deg, #4f6bf0, #7c4dff) !important; box-shadow: 0 12px 28px rgba(79,70,229,.45); padding: 0 !important; }
.st-key-chat_fab button p { color: #fff !important; font-size: 1.4rem !important; }
.st-key-chat_popup { position: fixed !important; right: 40px; bottom: 112px; z-index: 100001; width: 385px; background: #fff; border-radius: 20px; border: 1px solid #e8edf5;
  box-shadow: 0 24px 60px rgba(15,23,42,.22); padding: 0 !important; overflow: hidden; }
.st-key-chat_popup [data-testid="stVerticalBlock"] { gap: 0 !important; }
.pop-head { background: linear-gradient(120deg, #3a2f9e, #5a46d4); color: #fff; padding: 18px 22px; display: flex; align-items: center; gap: 14px; }
.pop-head .ai-ava { background: rgba(255,255,255,.18); width: 44px; height: 44px; }
.pop-head b { font-size: .78rem; display: block; } .pop-head span { font-size: .58rem; color: rgba(255,255,255,.8); display: block; margin-top: 3px; }
.pop-body { padding: 18px 20px 6px 20px; max-height: 320px; overflow-y: auto; }
.pop-b { border: 1px solid #e8edf5; border-radius: 10px; padding: 14px 14px; font-size: .68rem; color: #1e293b; margin-bottom: 10px; }
.pop-b.me { background: #2563eb; color: #fff; border-color: #2563eb; margin-left: 40px; }
.pop-sl { font-size: .5rem; font-weight: 800; letter-spacing: .12em; color: #8b96a8; margin: 18px 0 10px 0; }
.st-key-pop_sugg { padding: 0 20px 4px 20px; }
.st-key-pop_sugg [data-testid="stVerticalBlock"] { gap: 8px !important; }
[class*="st-key-ubn_"], [class*="st-key-ubn_"] > div, [class*="st-key-ubn_"] [data-testid="stButton"] { width: 100% !important; }
[class*="st-key-ubn_"] button { width: 100%; justify-content: space-between !important; border: 1px solid #e8edf5 !important; background: #fff !important; border-radius: 10px !important; min-height: 42px; padding: 0 14px !important; color: #1e293b !important; box-shadow: none; }
[class*="st-key-ubn_"] button > div { flex: 1; justify-content: flex-start !important; }
[class*="st-key-ubn_"] button p { text-align: left !important; font-size: .66rem !important; font-weight: 500 !important; color: #1e293b !important; }
[class*="st-key-ubn_"] button::after { content: "›"; font-size: 1.1rem; color: #64748b; }
.st-key-chat_close { position: absolute !important; top: 20px; right: 18px; z-index: 5; width: 32px !important; }
.st-key-chat_close button { background: transparent !important; border: none !important; color: #fff !important; min-height: 32px; padding: 0 !important; box-shadow: none; }
.st-key-chat_close button p { color: #fff !important; font-size: 1.1rem !important; }
.st-key-pop_form { padding: 12px 16px 16px 16px; border-top: 1px solid #edf1f7; }
/* phones / small tablets: popup and button must fit inside the screen */
.st-key-chat_popup { max-width: calc(100vw - 24px); max-height: calc(100vh - 120px); overflow-y: auto !important; }
@media (max-width: 640px) {
  .st-key-chat_fab { right: 16px; bottom: 16px; }
  .st-key-chat_popup { left: 12px !important; right: 12px !important; width: auto !important; bottom: 88px; border-radius: 16px; }
  .pop-body { max-height: 38vh; }
}
/* keep the input and the send button on one row at every width */
.st-key-pop_form [data-testid="stHorizontalBlock"], .st-key-ai_form [data-testid="stHorizontalBlock"] { flex-wrap: nowrap !important; gap: 10px !important; }
.st-key-pop_form [data-testid="stHorizontalBlock"] > [data-testid="stColumn"], .st-key-ai_form [data-testid="stHorizontalBlock"] > [data-testid="stColumn"] { min-width: 0 !important; width: auto !important; }
.st-key-pop_form [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:first-child, .st-key-ai_form [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:first-child { flex: 1 1 auto !important; }
.st-key-pop_form [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:last-child, .st-key-ai_form [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:last-child { flex: 0 0 56px !important; }
</style>
"""


def _next_holiday() -> str:
    today = date.today()
    cands = []
    for (m, d), (name, _) in HOLIDAYS.items():
        for y in (today.year, today.year + 1):
            dt = date(y, m, d)
            if dt >= today:
                cands.append((dt, name))
    dt, name = min(cands)
    return f"{name} on {dt:%b} {dt.day}, {dt.year}"


def answer(prompt: str):
    """Rule-based demo replies. Returns (text, page_to_open_or_None)."""
    q = prompt.lower()
    s = st.session_state
    if "leave" in q and ("balance" in q or "left" in q or "remaining" in q or "how many" in q):
        return "You have 12 annual leave days remaining (of 24), 7 sick days and 4 casual days.", None
    if "leave" in q:
        pend = sum(1 for r in s.leave_requests if r["Status"] == "Pending")
        return f"You have {pend} pending leave request(s). Open Leave to apply for time off.", "Leave"
    if "pay" in q or "salary" in q:
        return "Your April 2025 payslip is ready - net salary $6,425.00. You can download it from Payroll.", "Payroll"
    if "attend" in q or "check" in q:
        state = "You're checked in today." if s.get("checked_in") else "You haven't checked in yet today."
        return f"{state} You have 18 present days this month.", "Attendance"
    if "holiday" in q:
        return f"The next company holiday is {_next_holiday()}.", None
    if "skill" in q or "cv" in q:
        return f"Your profile lists {len(s.skills)} skills. Open CV & Skills to update them.", "CV & Skills"
    return "I can help with attendance, leave, payroll, CV & skills, announcements and holidays.", None


def _ask(prompt: str, navigate: bool = False):
    prompt = prompt.strip()
    if not prompt:
        return
    reply, page = answer(prompt)
    st.session_state.chat.append({"role": "user", "content": prompt})
    st.session_state.chat.append({"role": "assistant", "content": reply})
    if navigate and page:
        go_to(page)


def _bubbles(include_greeting: bool = True) -> str:
    sparkle = icon("sparkles", 18)
    rows = []
    if include_greeting:
        rows.append(f'<div class="ai-row"><div class="ai-mini">{sparkle}</div><div class="ai-b">{esc(GREETING)}</div></div>')
    return "".join(rows)


def render_ai_assistant():
    ensure_state()
    inject_css(EXTRA_CSS)

    with page_head("AI Assistant", "Your always-on guide to PeopleHub and HR services."):
        pass

    left, right = st.columns([22, 78], gap="medium")
    with left:
        st.markdown(compact(f"""
        <div class="u"><div class="ai-side"><div class="ib">{icon("sparkles", 38, "#fff", 1.6)}</div>
        <h3>PeopleHub AI</h3><span class="ai-online">Online now</span>
        <p>Ask me about company policies, payroll, leave, attendance, benefits, and more.</p>
        <div class="ai-priv">{icon("sparkles", 20, "#fff")}<div><b>Private &amp; secure</b><span>Your conversations stay confidential.</span></div></div>
        </div></div>
        """), unsafe_allow_html=True)

    with right:
        with st.container(key="uc_ai_chat"):
            st.markdown(compact(f"""
            <div class="u"><div class="ai-head" style="margin:-24px -24px 0 -24px"><div class="ai-ava">{icon("sparkles", 22)}</div>
            <div><div class="ai-ht">PeopleHub AI Assistant</div><div class="ai-hs"><i></i>Online · Replies instantly</div></div></div>
            <div class="ai-msgs" style="padding:24px 0 14px 0;min-height:0">{_bubbles()}</div></div>
            """), unsafe_allow_html=True)
            with st.container(horizontal=True, key="ai_chips"):
                for i, (label, q) in enumerate(CHIPS):
                    st.button(label, key=f"ubc_ai_{i}", on_click=_ask, args=(q, True))
            history = "".join(
                f'<div class="ai-row{" me" if m["role"] == "user" else ""}">'
                + ("" if m["role"] == "user" else f'<div class="ai-mini">{icon("sparkles", 18)}</div>')
                + f'<div class="ai-b">{esc(m["content"])}</div></div>'
                for m in st.session_state.chat[-8:])
            st.markdown(f'<div class="u"><div class="ai-msgs" style="padding:18px 0 0 0;min-height:300px">{history}</div></div>',
                        unsafe_allow_html=True)
            with st.container(key="ai_form"):
                with st.form("ai_page_form", clear_on_submit=True, border=False):
                    c1, c2 = st.columns([14, 1], vertical_alignment="center")
                    text = c1.text_input("Message", placeholder="Ask about leave, payroll, attendance…", label_visibility="collapsed")
                    sent = c2.form_submit_button("➤")
                if sent and text.strip():
                    _ask(text, navigate=False)
                    st.rerun()


def render_chat_widget():
    """Floating round button + popup. Call once from the app shell on every page."""
    ensure_state()
    inject_css(EXTRA_CSS)
    s = st.session_state
    is_open = s.chat_open

    if is_open:
        with st.container(key="chat_popup"):
            st.markdown(compact(f"""
            <div class="u"><div class="pop-head"><div class="ai-ava">{icon("sparkles", 22)}</div>
            <div><b>PeopleHub AI</b><span>Online now</span></div></div></div>
            """), unsafe_allow_html=True)
            st.button("✕", key="chat_close", on_click=lambda: s.update(chat_open=False))
            msgs = "".join(f'<div class="pop-b{" me" if m["role"] == "user" else ""}">{esc(m["content"])}</div>' for m in s.chat[-4:])
            st.markdown(compact(f"""
            <div class="u"><div class="pop-body"><div class="pop-b">Hi John! How can I help you today?</div>{msgs}
            <div class="pop-sl">SUGGESTED</div></div></div>
            """), unsafe_allow_html=True)
            with st.container(key="pop_sugg"):
                for i, (label, page) in enumerate(SUGGESTED):
                    st.button(label, key=f"ubn_pop_{i}", on_click=go_to, args=(page,))
            with st.container(key="pop_form"):
                with st.form("ai_pop_form", clear_on_submit=True, border=False):
                    c1, c2 = st.columns([5, 1], vertical_alignment="center")
                    text = c1.text_input("Message", placeholder="Type your question…", label_visibility="collapsed")
                    sent = c2.form_submit_button("➤")
                if sent and text.strip():
                    _ask(text)
                    st.rerun()

    st.button("✕" if is_open else "✦", key="chat_fab", on_click=lambda: s.update(chat_open=not s.chat_open))


render_employee_ai = render_ai_assistant


# ======================================================================================
# HR / Admin assistant (role-aware: it knows the admin modules and the live HR data)
# ======================================================================================
ADMIN_GREETING = "Hello! I can help you navigate HR operations, find workforce information, and open the correct admin module."
ADMIN_CHIPS = [("Show pending leave requests", "pending leave requests"), ("Open employee directory", "employee directory"),
               ("Find employees for a project", "find employees for a project"), ("Generate an HR report", "generate an HR report")]


def admin_answer(prompt: str):
    """Rule-based demo replies built from the live store. Returns (text, admin page to open or None)."""
    q = prompt.lower()
    t = store.totals()
    if "leave" in q or "time off" in q or "approve" in q:
        pend = [r for r in store.leave_list() if r["status"] == "Pending"]
        who = ", ".join(f'{r["emp"]} ({store.fmt_range(r)})' for r in pend[:3])
        return (f"There {'is' if len(pend) == 1 else 'are'} {len(pend)} pending leave request{'s' if len(pend) != 1 else ''}"
                f"{': ' + who if who else ''}. Opening Leave Requests so you can approve or reject them."), "Leave Requests"
    if "director" in q or "employee" in q or "headcount" in q or "people" in q:
        return f"PeopleHub has {t['total']} employees, {t['present']} present today and {t['on_leave']} on leave. Opening the employee directory.", "Employees"
    if "project" in q or "staff" in q or "skill" in q or "team" in q:
        active, assigned = store.project_stats()
        return f"There are {active} active projects with {assigned} employees assigned. Opening Project Staffing to match people by skill.", "Projects"
    if "report" in q or "analytic" in q or "export" in q or "csv" in q:
        return "You can create and download Workforce, Attendance, Payroll, Leave and Projects reports. Opening Reports.", "Reports"
    if "payroll" in q or "salary" in q or "payslip" in q:
        last = store.payroll()[0] if store.payroll() else None
        extra = f" Latest run: {last['month']} ({last['status']})." if last else ""
        return "Payroll is managed under Payroll." + extra, "Payroll"
    if "attend" in q or "late" in q or "absent" in q:
        return f"Today: {t['present']} present, {t['late']} late, {t['on_leave']} on leave and {t['absent']} absent. Opening Attendance.", "Attendance"
    if "holiday" in q:
        return "You can add, edit or remove company holidays; employees see the changes instantly. Opening Holidays.", "Holidays"
    if "announce" in q or "news" in q or "publish" in q:
        return "Publish an update and it appears in both portals. Opening Announcements.", "Announcements"
    return "I can open Employees, Attendance, Leave Requests, Payroll, Projects, Announcements, Holidays or Reports. Try 'show pending leave requests'.", None


def _admin_ask(prompt: str, navigate: bool = False) -> None:
    prompt = prompt.strip()
    if not prompt:
        return
    reply, page = admin_answer(prompt)
    chat = st.session_state.setdefault("admin_chat", [])
    chat.append({"role": "user", "content": prompt})
    chat.append({"role": "assistant", "content": reply, "page": page})
    if navigate and page:
        go_to(page)


ADMIN_CSS = """
<style>
.st-key-a_open button { background: #fff !important; border: 1px solid #cfd9f2 !important; border-radius: 10px !important; min-height: 38px; padding: 0 16px !important; box-shadow: none; }
.st-key-a_open button p { color: #2748d8 !important; font-size: .7rem !important; font-weight: 700 !important; }
.st-key-a_open { padding: 0 22px 8px 22px; background: #fafbff; }
</style>
"""


def render_admin_assistant():
    from utils.admin_layout import admin_head

    st.session_state.setdefault("admin_chat", [])
    admin_head("HR AI Assistant", "Navigate HR operations and get role-aware workforce guidance.")
    st.markdown(compact(ADMIN_CSS), unsafe_allow_html=True)
    chat = st.session_state.admin_chat
    with st.container(key="uc_a_chat"):
        bubbles = f'<div class="a-msg">{esc(ADMIN_GREETING)}</div>' + "".join(
            f'<div class="a-msg{" me" if m["role"] == "user" else ""}">{esc(m["content"])}</div>' for m in chat[-10:])
        st.markdown(compact(f"""
        <div class="u"><div class="a-chead"><div class="ai">AI</div><div><b>PeopleHub HR Assistant</b><span>Role-aware · Admin access</span></div></div>
        <div class="a-msgs">{bubbles}</div></div>
        """), unsafe_allow_html=True)
        last = next((m for m in reversed(chat) if m["role"] == "assistant"), None)
        if last and last.get("page"):
            with st.container(key="a_open"):
                st.button(f"Open {last['page']}  ›", key="ubg_a_open", on_click=go_to, args=(last["page"],))
        with st.container(horizontal=True, key="a_chips"):
            for i, (label, q) in enumerate(ADMIN_CHIPS):
                st.button(label, key=f"ubc_a_{i}", on_click=_admin_ask, args=(q, True))
        with st.container(key="a_form"):
            with st.form("a_chat_form", clear_on_submit=True, border=False):
                c1, c2 = st.columns([14, 1.6], vertical_alignment="center")
                text = c1.text_input("Message", placeholder="Ask about HR operations...", label_visibility="collapsed")
                sent = c2.form_submit_button("Send", use_container_width=True)
            if sent and text.strip():
                _admin_ask(text)
                st.rerun()