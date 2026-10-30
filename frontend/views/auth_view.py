"""
Authentication View for PeopleHub HRMS.
Pixel-matched split-screen sign-in from the Figma design.

How it works
- The whole screen is plain HTML/CSS rendered with st.markdown (same approach as the
  original file), so the layout is identical to Figma.
- Role cards are real radio inputs styled as cards (pure CSS, no JavaScript needed).
- The form is a normal GET form; credentials are read from the query string and sent
  to authenticate_user(role, emp_id, password), exactly like the original flow.
- The Show/Hide password link is wired with a tiny script injected through
  components.html (st.markdown strips <script> tags).
"""
import html as html_lib
import streamlit as st
import streamlit.components.v1 as components
from services.auth_service import authenticate_user

VALID_ROLES = ("Employee", "HR / Admin")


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

.ph-wrap, .ph-wrap * { box-sizing: border-box; font-family: 'Manrope', -apple-system, 'Segoe UI', sans-serif; }
.ph-wrap {
  position: fixed; top: 0; left: 0; width: 100vw; height: 100vh; z-index: 999999;
  display: flex; background: #fff; overflow: hidden; -webkit-font-smoothing: antialiased;
}
.ph-wrap h1, .ph-wrap h2, .ph-wrap p { margin: 0 !important; padding: 0 !important; }
.ph-wrap .ph-headline { font-size: clamp(2.4rem, 3.7vw, 3.55rem) !important; font-weight: 500 !important; line-height: 1.1 !important; letter-spacing: -.045em !important; color: #fff !important; }
.ph-wrap .ph-lede { margin-top: 22px !important; font-size: .92rem !important; line-height: 1.65 !important; color: #93a9dd !important; font-weight: 400 !important; }
.ph-wrap .ph-title { font-size: 2.15rem !important; font-weight: 500 !important; line-height: 1.15 !important; letter-spacing: -.04em !important; color: #0b1530 !important; }
.ph-wrap .ph-sub { margin: 10px 0 40px 0 !important; font-size: .8rem !important; line-height: 1.4 !important; color: #7b879c !important; }

/* ======================= LEFT HERO ======================= */
.ph-hero {
  position: relative; width: 45%; flex-shrink: 0; overflow: hidden;
  padding: 50px 68px; color: #fff; display: flex; flex-direction: column;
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
.ph-panel { flex: 1; display: flex; align-items: center; justify-content: center; padding: 40px 48px; overflow-y: auto; background: #fff; }
.ph-card { width: 100%; max-width: 512px; }
.ph-welcome { font-size: .66rem; font-weight: 800; color: #2563eb; letter-spacing: .2em; margin-bottom: 14px; }
.ph-error { background: #fef2f2; border: 1px solid #fecaca; color: #b91c1c; padding: 10px 14px; border-radius: 10px; font-size: .82rem; margin-bottom: 20px; }

.ph-label { display: block; font-size: .7rem; font-weight: 700; color: #1e293b; margin-bottom: 9px; }
.ph-field { position: relative; margin-bottom: 24px; }
.ph-icon { position: absolute; left: 18px; top: 50%; transform: translateY(-50%); display: flex; pointer-events: none; }
.ph-input {
  width: 100%; height: 58px; padding: 0 70px 0 52px; border: 1px solid #dfe5ee; border-radius: 12px;
  background: #fff; color: #0f172a; font-size: .82rem; font-weight: 500; outline: none;
  transition: border-color .15s, box-shadow .15s;
}
.ph-input::placeholder { color: #8b96a8; font-weight: 500; }
.ph-input:focus { border-color: #3b82f6; box-shadow: 0 0 0 3px rgba(59,130,246,.14); }
.ph-toggle {
  position: absolute; right: 22px; top: 50%; transform: translateY(-50%);
  background: none; border: none; cursor: pointer; color: #2748d8; font-size: .68rem; font-weight: 700; padding: 4px;
}

/* role cards = labels wrapping a hidden radio (pure CSS, no JS, no for= needed) */
.ph-radio { position: absolute; inset: 0; width: 100%; height: 100%; margin: 0; opacity: 0; cursor: pointer; z-index: 2; }
.ph-roles { display: flex; gap: 12px; margin-bottom: 20px; }
.ph-role {
  flex: 1; height: 78px; display: flex; align-items: center; gap: 14px; padding: 0 14px; position: relative;
  border: 1px solid #e3e8f0; border-radius: 12px; background: #fff; cursor: pointer; user-select: none; transition: all .15s;
}
.ph-role:hover { border-color: #c7d2e4; }
.ph-badge {
  width: 40px; height: 40px; flex-shrink: 0; border-radius: 10px; background: #eef1f6; color: #4b5a73;
  display: flex; align-items: center; justify-content: center; font-size: .55rem; font-weight: 800; letter-spacing: .04em;
}
.ph-rtitle { font-size: .74rem; font-weight: 700; color: #0f172a; }
.ph-rsub { font-size: .62rem; color: #7b879c; margin-top: 4px; font-weight: 500; }
.ph-role:has(.ph-radio:checked),
.ph-roles:not(:has(.ph-radio-hr:checked)) .ph-role-emp { border-color: #5b8def; background: #f4f7ff; box-shadow: 0 0 0 1px #5b8def inset; }
.ph-role:has(.ph-radio:checked) .ph-badge,
.ph-roles:not(:has(.ph-radio-hr:checked)) .ph-role-emp .ph-badge { background: #e3ecff; color: #2748d8; }
.ph-role:has(.ph-radio:focus-visible) { outline: 2px solid #3b82f6; outline-offset: 2px; }

.ph-submit {
  width: 100%; height: 58px; border: none; border-radius: 12px; cursor: pointer;
  background: linear-gradient(90deg, #2563eb 0%, #5c6fe6 100%); color: #fff; font-size: .8rem; font-weight: 700;
  display: flex; align-items: center; justify-content: center; gap: 12px;
  box-shadow: 0 10px 24px rgba(59,100,235,.28); transition: transform .15s, box-shadow .15s;
}
.ph-submit:hover { transform: translateY(-1px); box-shadow: 0 14px 28px rgba(59,100,235,.36); }

.ph-trust { display: flex; align-items: center; justify-content: center; gap: 12px; margin-top: 22px; }
.ph-dot { width: 28px; height: 28px; border-radius: 50%; background: #e8f8f0; display: flex; align-items: center; justify-content: center; flex-shrink: 0; }
.ph-ttitle { font-size: .66rem; font-weight: 700; color: #0f172a; }
.ph-tsub { font-size: .6rem; color: #8b96a8; margin-top: 2px; }

@media (max-width: 950px) {
  .ph-wrap { flex-direction: column; overflow-y: auto; }
  .ph-hero { width: 100%; min-height: 420px; padding: 32px 28px; }
  .ph-hero-body { margin: 36px 0; }
  .ph-panel { padding: 36px 24px; overflow: visible; flex: none; }
}
</style>
"""

BODY = """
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
<div class="ph-foot">© 2025 PeopleHub Inc. · Employee Portal v2.4</div>
</section>

<section class="ph-panel">
<div class="ph-card">
<div class="ph-welcome">WELCOME BACK</div>
<h2 class="ph-title">Sign in to PeopleHub</h2>
<p class="ph-sub">Enter your assigned credentials and select your portal role.</p>
__ERROR__
<form id="ph_form" method="GET" action="" autocomplete="off">

<label class="ph-label" for="ph_emp">Employee ID</label>
<div class="ph-field">
<span class="ph-icon"><svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="#7b879c" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2"/><circle cx="12" cy="7" r="4"/></svg></span>
<input class="ph-input" id="ph_emp" type="text" name="emp_id" placeholder="Enter employee ID" required autocomplete="off" />
</div>

<label class="ph-label" for="ph_pwd">Password</label>
<div class="ph-field">
<span class="ph-icon"><svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="#7b879c" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><rect x="4" y="11" width="16" height="10" rx="2"/><path d="M8 11V7a4 4 0 0 1 8 0v4"/></svg></span>
<input class="ph-input" id="ph_pwd" type="password" name="password" placeholder="Enter password" required autocomplete="off" />
<button type="button" class="ph-toggle" id="ph_toggle">Show</button>
</div>

<label class="ph-label">Sign in as</label>
<div class="ph-roles">
<label class="ph-role ph-role-emp"><input class="ph-radio" type="radio" name="role" value="Employee" /><span class="ph-badge">EMP</span><div><div class="ph-rtitle">Employee</div><div class="ph-rsub">My personal workspace</div></div></label>
<label class="ph-role"><input class="ph-radio ph-radio-hr" type="radio" name="role" value="HR / Admin" /><span class="ph-badge">HR</span><div><div class="ph-rtitle">HR / Admin</div><div class="ph-rsub">Management console</div></div></label>
</div>

<button type="submit" class="ph-submit">Sign In
<svg width="22" height="14" viewBox="0 0 22 14" fill="none" stroke="#fff" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"><path d="M1 7h19M14 1l6 6-6 6"/></svg>
</button>
</form>

<div class="ph-trust">
<span class="ph-dot"><svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="#10b981" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"><polyline points="20 6 9 17 4 12"/></svg></span>
<div><div class="ph-ttitle">Secure sign in</div><div class="ph-tsub">Your session is protected and role-restricted.</div></div>
</div>
</div>
</section>
</div>
"""

# st.markdown strips <script>, so the Show/Hide toggle is attached from a zero-height
# components.html iframe (same origin) using one delegated click listener on the page.
TOGGLE_JS = """
<script>
(function () {
  var doc = window.parent.document;
  if (window.parent.__phToggleBound) return;
  window.parent.__phToggleBound = true;
  doc.addEventListener('click', function (e) {
    var btn = e.target.closest && e.target.closest('#ph_toggle');
    if (!btn) return;
    var pwd = doc.getElementById('ph_pwd');
    if (!pwd) return;
    var show = pwd.type === 'password';
    pwd.type = show ? 'text' : 'password';
    btn.textContent = show ? 'Hide' : 'Show';
  });
})();
</script>
"""


def render_auth_view():
    # 1. Read the submitted credentials (set by the GET form)
    emp_id = st.query_params.get("emp_id")
    password = st.query_params.get("password")
    role = st.query_params.get("role", "Employee")
    if role not in VALID_ROLES:
        role = "Employee"

    error_msg = ""
    if emp_id and password:
        success, message = authenticate_user(role, emp_id.strip(), password.strip())
        st.query_params.clear()  # never leave the password sitting in the URL
        if success:
            st.session_state.authenticated = True
            st.session_state.user_role = role
            st.session_state.current_page = "Dashboard"
            st.rerun()
        else:
            error_msg = message or "Invalid credentials. Please try again."

    # 2. Render
    error_html = (
        f'<div class="ph-error">⚠️ {html_lib.escape(str(error_msg))}</div>' if error_msg else ""
    )
    body = (
        BODY.replace("__ERROR__", error_html)
    )
    st.markdown(_compact(CSS) + _compact(body), unsafe_allow_html=True)
    components.html(TOGGLE_JS, height=0)
