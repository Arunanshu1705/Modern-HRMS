"""
Public home page: what PeopleHub is (left) and sign-in / registration (right).

Credentials go through normal Streamlit forms, so they travel over the app's own connection and never
appear in the URL, the browser history or server logs.
"""
import html as html_lib

import streamlit as st

from services.auth_service import EMPLOYEE_PORTAL, HR_PORTAL, authenticate_user, register_user


def _compact(s: str) -> str:
    """Remove indentation/blank lines so Markdown never turns the HTML into a code block."""
    return "\n".join(line.strip() for line in s.splitlines() if line.strip())


CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Manrope:wght@400;500;600;700;800&display=swap');

header, footer, #MainMenu, [data-testid="stHeader"], [data-testid="stToolbar"],
[data-testid="stSidebar"], [data-testid="collapsedControl"], [data-testid="stDecoration"] {
  display: none !important;
}
.stApp { background: #ffffff !important; }
.block-container, [data-testid="stMainBlockContainer"] { padding: 0 !important; max-width: 100% !important; }

.ph-wrap, .ph-wrap *, .st-key-auth_card, .st-key-auth_card div, .st-key-auth_card h2, .st-key-auth_card p, .st-key-auth_card label, .st-key-auth_card input, .st-key-auth_card button { font-family: 'Manrope', -apple-system, 'Segoe UI', sans-serif; }
.ph-wrap, .ph-wrap * { box-sizing: border-box; }
.ph-wrap { position: fixed; top: 0; left: 0; width: 45vw; height: 100vh; display: flex; -webkit-font-smoothing: antialiased; }
.ph-wrap h1, .ph-wrap p { margin: 0 !important; padding: 0 !important; }
.ph-wrap .ph-headline { font-size: clamp(2.2rem, 3.7vw, 3.55rem) !important; font-weight: 500 !important; line-height: 1.1 !important; letter-spacing: -.045em !important; color: #fff !important; }
.ph-wrap .ph-lede { margin-top: 22px !important; font-size: .92rem !important; line-height: 1.65 !important; color: #93a9dd !important; font-weight: 400 !important; }

/* ======================= LEFT HERO ======================= */
.ph-hero {
  position: relative; width: 100%; overflow-x: hidden; overflow-y: auto;
  padding: 50px clamp(28px, 4.5vw, 68px); color: #fff; display: flex; flex-direction: column;
  background:
    radial-gradient(ellipse 60% 45% at 100% 0%, rgba(76,52,190,.55), transparent 70%),
    radial-gradient(ellipse 55% 40% at 0% 85%, rgba(20,70,190,.55), transparent 70%),
    linear-gradient(160deg, #061a45 0%, #07173d 40%, #050f2b 100%);
}
.ph-ring { position: absolute; border: 1px solid rgba(120,140,220,.16); border-radius: 50%; pointer-events: none; }
.ph-ring.r1 { width: 900px; height: 900px; right: -520px; top: 120px; }
.ph-ring.r2 { width: 640px; height: 640px; right: -440px; top: 230px; border-color: rgba(120,140,220,.22); }
.ph-brand { display: flex; align-items: center; gap: 14px; position: relative; z-index: 1; }
.ph-logo {
  width: 52px; height: 52px; border-radius: 14px; background: linear-gradient(135deg,#3b82f6,#7c4dff);
  display: flex; align-items: center; justify-content: center; box-shadow: 0 8px 24px rgba(79,70,229,.45);
}
.ph-brand-name { font-size: 1.45rem; font-weight: 700; letter-spacing: -.01em; line-height: 1.1; color: #fff; }
.ph-brand-tag { font-size: .62rem; letter-spacing: .22em; color: #7f9ad6; margin-top: 4px; font-weight: 600; }
.ph-hero-body { position: relative; z-index: 1; margin: auto 0; padding-top: 20px; }
.ph-eyebrow { font-size: .68rem; letter-spacing: .2em; color: #2f8bff; font-weight: 700; margin-bottom: 18px; }
.ph-headline { max-width: 640px; }
.ph-lede { max-width: 520px; }
.ph-features { margin-top: 34px; display: flex; flex-direction: column; gap: 14px; }
.ph-feature { display: flex; align-items: center; gap: 16px; }
.ph-num {
  width: 42px; height: 42px; flex-shrink: 0; border-radius: 11px; border: 1px solid rgba(96,130,230,.45);
  background: rgba(37,70,160,.28); color: #7fa6ff; font-weight: 700; font-size: .78rem;
  display: flex; align-items: center; justify-content: center;
}
.ph-ftitle { font-size: .84rem; font-weight: 700; color: #fff; }
.ph-fsub { font-size: .74rem; color: #8aa0d4; margin-top: 3px; }
.ph-foot { position: relative; z-index: 1; font-size: .68rem; color: #5f78b3; }


/* ======================= RIGHT FORM ======================= */
.st-key-auth_card { margin-left: 45vw; width: 55vw !important; min-height: 100vh; padding: 40px 48px; display: flex; flex-direction: column; justify-content: center; align-items: center; gap: 14px; }
.st-key-auth_card > * { width: 100% !important; max-width: 512px; }
.ph-welcome { font-size: .66rem; font-weight: 800; color: #2563eb; letter-spacing: .2em; margin-bottom: 14px; }
.st-key-auth_card .ph-title { font-size: 2.15rem !important; font-weight: 500 !important; line-height: 1.15 !important; letter-spacing: -.04em !important; color: #0b1530 !important; margin: 0 !important; padding: 0 !important; }
.st-key-auth_card .ph-sub { margin: 10px 0 6px 0 !important; font-size: .8rem !important; line-height: 1.4 !important; color: #7b879c !important; }
.ph-error, .ph-ok { padding: 10px 14px; border-radius: 10px; font-size: .82rem; border: 1px solid; }
.ph-error { background: #fef2f2; border-color: #fecaca; color: #b91c1c; }
.ph-ok { background: #ecfdf5; border-color: #a7f3d0; color: #047857; }
.st-key-auth_card [data-testid="stForm"] { border: none !important; padding: 0 !important; }
.st-key-auth_card [data-testid="stWidgetLabel"] p { font-size: .72rem !important; font-weight: 700 !important; color: #1e293b !important; }
.st-key-auth_card [data-testid="stTextInputRootElement"] { min-height: 50px; border-radius: 12px !important; border: 1px solid #dfe5ee !important; background: #fff !important; }
.st-key-auth_card input { font-size: .84rem !important; background: #fff !important; color: #0f172a !important; }
.st-key-auth_card [data-testid="stTextInputRootElement"] button { background: transparent !important; }
.st-key-auth_card [role="radiogroup"] { gap: 12px !important; width: 100%; }
.st-key-auth_role [role="radiogroup"] > label { flex: 1; border: 1px solid #e3e8f0; border-radius: 12px; padding: 14px 16px; margin: 0; background: #fff; }
.st-key-auth_role [role="radiogroup"] > label:has(input:checked) { border-color: #5b8def; background: #f4f7ff; box-shadow: 0 0 0 1px #5b8def inset; }
.st-key-auth_role [role="radiogroup"] > label p { font-size: .8rem !important; font-weight: 700 !important; color: #0f172a !important; }
.st-key-auth_card [data-testid="stFormSubmitButton"] button { width: 100%; min-height: 54px; border: none !important; border-radius: 12px !important; background: linear-gradient(90deg, #2563eb 0%, #5c6fe6 100%) !important; box-shadow: 0 10px 24px rgba(59,100,235,.28); }
.st-key-auth_card [data-testid="stFormSubmitButton"] button p { color: #fff !important; font-size: .84rem !important; font-weight: 700 !important; }
.ph-trust { display: flex; align-items: center; justify-content: center; gap: 12px; margin-top: 6px; }
.ph-dot { width: 28px; height: 28px; border-radius: 50%; background: #e8f8f0; display: flex; align-items: center; justify-content: center; flex-shrink: 0; }
.ph-ttitle { font-size: .66rem; font-weight: 700; color: #0f172a; }
.ph-tsub { font-size: .6rem; color: #8b96a8; margin-top: 2px; }

@media (max-width: 950px) {
  .ph-wrap { position: static; width: 100%; height: auto; }
  .ph-hero { padding: 32px 28px; } .ph-hero-body { margin: 28px 0; }
  .st-key-auth_card { margin-left: 0; width: 100% !important; min-height: 0; padding: 32px 24px; }
}
</style>
"""

HERO = """
<div class="ph-wrap">
<section class="ph-hero">
<div class="ph-ring r1"></div><div class="ph-ring r2"></div>
<div class="ph-brand">
<div class="ph-logo">
<svg width="34" height="34" viewBox="0 0 28 28" fill="none">
<rect x="4.5" y="9" width="4.6" height="14" rx="2.3" fill="#fff" transform="rotate(-10 6.8 16)"/>
<rect x="11.7" y="4.5" width="4.6" height="19" rx="2.3" fill="#fff"/>
<rect x="18.9" y="8" width="4.6" height="15" rx="2.3" fill="#fff" transform="rotate(10 21.2 15.5)"/>
</svg>
</div>
<div><div class="ph-brand-name">PeopleHub</div><div class="ph-brand-tag">WORK · GROW · BELONG</div></div>
</div>
<div class="ph-hero-body">
<div class="ph-eyebrow">PEOPLE OPERATIONS, SIMPLIFIED</div>
<h1 class="ph-headline">Everything your people need, in one place.</h1>
<p class="ph-lede">Access your employee workspace or manage the organization through the secure HR administration portal.</p>
<div class="ph-features">
<div class="ph-feature"><div class="ph-num">01</div><div><div class="ph-ftitle">Employee self-service</div><div class="ph-fsub">Attendance, leave, payroll, skills and more.</div></div></div>
<div class="ph-feature"><div class="ph-num">02</div><div><div class="ph-ftitle">HR administration</div><div class="ph-fsub">People, projects, payroll and workforce insights.</div></div></div>
<div class="ph-feature"><div class="ph-num">03</div><div><div class="ph-ftitle">Role-based access</div><div class="ph-fsub">A focused and secure workspace for every role.</div></div></div>
</div>
</div>
<div class="ph-foot">© PeopleHub Inc.</div>
</section>
</div>
"""

TRUST = """
<div class="ph-trust">
<span class="ph-dot"><svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="#10b981" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"><polyline points="20 6 9 17 4 12"/></svg></span>
<div><div class="ph-ttitle">Secure sign in</div><div class="ph-tsub">Your session is protected and role-restricted.</div></div>
</div>
"""


def _html(text: str) -> None:
    st.markdown(_compact(text), unsafe_allow_html=True)


def _heading(eyebrow: str, title: str, sub: str) -> None:
    _html(f'<div class="ph-welcome">{eyebrow}</div><h2 class="ph-title">{title}</h2><p class="ph-sub">{sub}</p>')


def _sign_in() -> None:
    _heading("WELCOME BACK", "Sign in to PeopleHub", "Enter your credentials and choose your portal.")
    notice = st.session_state.pop("auth_notice", "")
    slot = st.empty()
    if notice:
        slot.markdown(f'<div class="ph-error">{html_lib.escape(notice)}</div>', unsafe_allow_html=True)
    with st.form("login_form", border=False):
        user_id = st.text_input("User ID", placeholder="Enter your user ID", autocomplete="username")
        password = st.text_input("Password", type="password", placeholder="Enter password", autocomplete="current-password")
        with st.container(key="auth_role"):
            portal = st.radio("Sign in as", [EMPLOYEE_PORTAL, HR_PORTAL], horizontal=True)
        submitted = st.form_submit_button("Sign In  →", use_container_width=True)
    if submitted:
        ok, message = authenticate_user(portal, user_id.strip(), password)
        if ok:
            st.rerun()
        slot.markdown(f'<div class="ph-error">{html_lib.escape(message)}</div>', unsafe_allow_html=True)
    _html(TRUST)


def _register() -> None:
    _heading("NEW HERE?", "Create your account", "Use the employee ID and work email HR has on record. HR approves every new account.")
    slot = st.empty()
    with st.form("register_form", border=False):
        c1, c2 = st.columns(2)
        code = c1.text_input("Employee ID", placeholder="e.g. EMP007")
        email = c2.text_input("Work email", placeholder="name@company.com")
        user_id = st.text_input("Choose a user ID", placeholder="Letters, numbers, dot, dash or underscore", autocomplete="username")
        c3, c4 = st.columns(2)
        password = c3.text_input("Password", type="password", placeholder="8+ characters", autocomplete="new-password")
        again = c4.text_input("Repeat password", type="password", autocomplete="new-password")
        submitted = st.form_submit_button("Create account", use_container_width=True)
    if not submitted:
        return
    if not all((code.strip(), email.strip(), user_id.strip(), password)):
        ok, message = False, "Please fill in every field."
    elif password != again:
        ok, message = False, "The passwords do not match."
    else:
        ok, message = register_user(code.strip(), email.strip(), user_id.strip(), password)
    slot.markdown(f'<div class="{"ph-ok" if ok else "ph-error"}">{html_lib.escape(message)}</div>', unsafe_allow_html=True)


def render_auth_view() -> None:
    _html(CSS)
    _html(HERO)
    with st.container(key="auth_card"):
        mode = st.segmented_control("Mode", ["Sign in", "Register"], default="Sign in", label_visibility="collapsed", key="auth_mode")
        if mode == "Register":
            _register()
        else:
            _sign_in()
