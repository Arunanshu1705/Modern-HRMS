"""
AI Assistant: full page (render_ai_assistant) and the floating chat widget (render_chat_widget).

The widget is meant to be called once from the app shell, after the page content, so the
round button + popup appear on every page. Both share st.session_state.chat.
Every message goes to the backend assistant (/api/chatbot/chat), which applies the user's role.
"""
import streamlit as st

from services.api_client import ApiError, send
from utils.ui import compact, ensure_state, esc, go_to, icon, inject_css, page_head

CHIPS = [("Show my leave balance", "leave balance"), ("Where is my payslip?", "payslip"),
         ("My attendance", "my attendance"), ("Upcoming holidays", "holidays")]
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
.st-key-ai_chips, .st-key-pop_chips, .st-key-ai_confirm, .st-key-ai_open { padding: 0 24px 0 72px; } .st-key-pop_confirm, .st-key-pop_open { padding: 0 20px 12px 20px; }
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


# Page keys used by the backend -> page names of each portal
PAGES = {"attendance": "Attendance", "leave": "Leave", "payroll": "Payroll", "cv_skills": "CV & Skills",
         "announcements": "Announcements", "holidays": "Holidays"}
ADMIN_PAGES = {**PAGES, "leave": "Leave Requests", "cv_skills": "Projects", "employees": "Employees", "reports": "Reports"}


def _greeting() -> str:
    return f"Hi {(st.session_state.get('user_name') or 'there').split()[0]}! I'm your PeopleHub assistant. How can I help you today?"


def _ask(prompt: str, admin: bool = False) -> None:
    """Send one message to the backend assistant and keep the reply."""
    prompt = prompt.strip()
    if not prompt:
        return
    s = st.session_state
    ensure_state()
    s.chat.append({"role": "user", "content": prompt})
    s.chat_proposal = None
    body = {"message": prompt[:2000]}
    if s.chat_session:
        body["session_id"] = s.chat_session
    try:
        data = send("POST", "/chatbot/chat", body)
    except ApiError as exc:
        s.chat.append({"role": "assistant", "content": str(exc), "page": None})
        return
    s.chat_session = data["session_id"]
    action = data.get("action_data") or {}
    page = (ADMIN_PAGES if admin else PAGES).get(action.get("page")) if data["action_type"] == "navigate" else None
    if data["action_type"] == "apply_leave":
        s.chat_proposal = action
    s.chat.append({"role": "assistant", "content": data["response"], "page": page})


def _confirm_leave() -> None:
    s = st.session_state
    proposal, s.chat_proposal = s.chat_proposal, None
    if not proposal:
        return
    try:
        send("POST", "/leave/request", {k: proposal[k] for k in ("leave_type_id", "start_date", "end_date", "reason")})
        text = "Done. Your leave request was submitted and is waiting for HR approval."
    except ApiError as exc:
        text = f"I could not submit the request: {exc}"
    s.chat.append({"role": "assistant", "content": text, "page": None})


def _discard() -> None:
    st.session_state.chat_proposal = None
    st.session_state.chat.append({"role": "assistant", "content": "Okay, nothing was submitted.", "page": None})


def _follow_up(prefix: str) -> None:
    """Confirmation buttons, or a shortcut to the page the last reply is about."""
    s = st.session_state
    last = next((m for m in reversed(s.chat) if m["role"] == "assistant"), None)
    if s.chat_proposal:
        with st.container(horizontal=True, key=f"{prefix}_confirm"):
            st.button("Confirm and submit", key=f"ubc_{prefix}_yes", on_click=_confirm_leave)
            st.button("Cancel", key=f"ubc_{prefix}_no", on_click=_discard)
    elif last and last.get("page"):
        with st.container(horizontal=True, key=f"{prefix}_open"):
            st.button(f"Open {last['page']}  ›", key=f"ubc_{prefix}_open", on_click=go_to, args=(last["page"],))


def _text(content: str) -> str:
    return esc(content).replace("\n", "<br>")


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
        <p>Ask me about payroll, leave, attendance, holidays, announcements and your skills.</p>
        <div class="ai-priv">{icon("sparkles", 20, "#fff")}<div><b>Private &amp; secure</b><span>Your conversations stay confidential.</span></div></div>
        </div></div>
        """), unsafe_allow_html=True)

    with right:
        with st.container(key="uc_ai_chat"):
            st.markdown(compact(f"""
            <div class="u"><div class="ai-head" style="margin:-24px -24px 0 -24px"><div class="ai-ava">{icon("sparkles", 22)}</div>
            <div><div class="ai-ht">PeopleHub AI Assistant</div><div class="ai-hs"><i></i>Online · Replies instantly</div></div></div>
            <div class="ai-msgs" style="padding:24px 0 14px 0;min-height:0"><div class="ai-row"><div class="ai-mini">{icon("sparkles", 18)}</div><div class="ai-b">{esc(_greeting())}</div></div></div></div>
            """), unsafe_allow_html=True)
            with st.container(horizontal=True, key="ai_chips"):
                for i, (label, q) in enumerate(CHIPS):
                    st.button(label, key=f"ubc_ai_{i}", on_click=_ask, args=(q,))
            history = "".join(
                f'<div class="ai-row{" me" if m["role"] == "user" else ""}">'
                + ("" if m["role"] == "user" else f'<div class="ai-mini">{icon("sparkles", 18)}</div>')
                + f'<div class="ai-b">{_text(m["content"])}</div></div>'
                for m in st.session_state.chat[-20:])
            st.markdown(f'<div class="u"><div class="ai-msgs" style="padding:18px 0 0 0;min-height:300px">{history}</div></div>',
                        unsafe_allow_html=True)
            _follow_up("ai")
            with st.container(key="ai_form"):
                with st.form("ai_page_form", clear_on_submit=True, border=False):
                    c1, c2 = st.columns([14, 1], vertical_alignment="center")
                    text = c1.text_input("Message", placeholder="Ask about leave, payroll, attendance…", label_visibility="collapsed", max_chars=2000)
                    sent = c2.form_submit_button("➤")
                if sent and text.strip():
                    _ask(text)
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
            msgs = "".join(f'<div class="pop-b{" me" if m["role"] == "user" else ""}">{_text(m["content"])}</div>' for m in s.chat[-6:])
            st.markdown(compact(f"""
            <div class="u"><div class="pop-body"><div class="pop-b">{esc(_greeting())}</div>{msgs}
            <div class="pop-sl">SUGGESTED</div></div></div>
            """), unsafe_allow_html=True)
            _follow_up("pop")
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


# ======================================================================================
# HR / Admin assistant (same backend, admin pages)
# ======================================================================================
ADMIN_GREETING = "Hello! I can help you navigate HR operations, find workforce information, and open the correct admin module."
ADMIN_CHIPS = [("Show pending leave requests", "pending leave requests"), ("Open employee directory", "employee directory"),
               ("Who is in today?", "attendance overview"), ("Generate an HR report", "generate an HR report")]


ADMIN_CSS = """
<style>
.st-key-a_open button { background: #fff !important; border: 1px solid #cfd9f2 !important; border-radius: 10px !important; min-height: 38px; padding: 0 16px !important; box-shadow: none; }
.st-key-a_open button p { color: #2748d8 !important; font-size: .7rem !important; font-weight: 700 !important; }
.st-key-a_open, .st-key-a_confirm { padding: 0 22px 8px 22px; background: #fafbff; }
</style>
"""


def render_admin_assistant():
    from utils.admin_layout import admin_head

    ensure_state()
    admin_head("HR AI Assistant", "Navigate HR operations and get role-aware workforce guidance.")
    st.markdown(compact(ADMIN_CSS), unsafe_allow_html=True)
    chat = st.session_state.chat
    with st.container(key="uc_a_chat"):
        bubbles = f'<div class="a-msg">{esc(ADMIN_GREETING)}</div>' + "".join(
            f'<div class="a-msg{" me" if m["role"] == "user" else ""}">{_text(m["content"])}</div>' for m in chat[-20:])
        st.markdown(compact(f"""
        <div class="u"><div class="a-chead"><div class="ai">AI</div><div><b>PeopleHub HR Assistant</b><span>Role-aware · Admin access</span></div></div>
        <div class="a-msgs">{bubbles}</div></div>
        """), unsafe_allow_html=True)
        _follow_up("a")
        with st.container(horizontal=True, key="a_chips"):
            for i, (label, q) in enumerate(ADMIN_CHIPS):
                st.button(label, key=f"ubc_a_{i}", on_click=_ask, args=(q, True))
        with st.container(key="a_form"):
            with st.form("a_chat_form", clear_on_submit=True, border=False):
                c1, c2 = st.columns([14, 1.6], vertical_alignment="center")
                text = c1.text_input("Message", placeholder="Ask about HR operations...", label_visibility="collapsed", max_chars=2000)
                sent = c2.form_submit_button("Send", use_container_width=True)
            if sent and text.strip():
                _ask(text, admin=True)
                st.rerun()
