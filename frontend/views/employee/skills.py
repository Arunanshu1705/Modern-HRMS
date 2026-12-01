"""
Employee > CV & Skills page.
Profile card, contact details, summary, skills and tools, experience, certifications, projects, CV export.
"""
from datetime import date

import streamlit as st

from services.api_client import attempt
from utils import me
from utils.ui import card_title, compact, ensure_state, esc, inject_css, page_head

LEVELS = {1: "Beginner", 2: "Basic", 3: "Intermediate", 4: "Advanced", 5: "Expert"}
CONTACT = [("phone", "Phone"), ("address", "Address"), ("city", "City"), ("state", "State"), ("postal_code", "Postal code"), ("country", "Country")]

EXTRA_CSS = """
<style>
.sk-prof { text-align: center; padding-top: 4px; }
.sk-avatar { width: 104px; height: 104px; border-radius: 26px; margin: 0 auto; display: flex; align-items: center; justify-content: center;
  background: linear-gradient(135deg, #3b82f6, #7c4dff); color: #fff; font-size: 2rem; font-weight: 800; letter-spacing: .02em;
  box-shadow: 0 0 0 6px #eef2ff, 0 12px 28px rgba(79,70,229,.25); }
.u .sk-name { font-size: 1.2rem !important; font-weight: 500 !important; color: #0b1530 !important; margin-top: 18px !important; letter-spacing: -.01em; }
.u .sk-role { font-size: .74rem !important; color: #6b7a90 !important; margin-top: 8px !important; }
.sk-dept { display: inline-flex; margin-top: 16px; }
.sk-facts { display: grid; grid-template-columns: 1fr 1fr; border-top: 1px solid #edf1f7; border-bottom: 1px solid #edf1f7; margin: 22px 0 22px 0; padding: 18px 0; }
.sk-facts small { display: block; font-size: .5rem; font-weight: 700; letter-spacing: .08em; color: #8b96a8; }
.sk-facts b { display: block; font-size: .8rem; color: #0b1530; margin-top: 8px; font-weight: 700; }
.u .sk-sum { font-size: .76rem !important; line-height: 1.7 !important; color: #5b6b82 !important; margin-top: 18px !important; }
.sk-chips { display: flex; flex-wrap: wrap; gap: 12px; margin-top: 22px; }
.sk-chip { background: #eef3ff; color: #1e3a8a; border: 1px solid #dbe5fb; border-radius: 10px; padding: 11px 16px; font-size: .7rem; font-weight: 600; }
.sk-exp { display: flex; gap: 16px; margin-top: 24px; }
.sk-dotw { padding-top: 6px; }
.sk-dot { width: 18px; height: 18px; border-radius: 50%; background: #dbe5fb; display: flex; align-items: center; justify-content: center; }
.sk-dot i { width: 8px; height: 8px; border-radius: 50%; background: #2563eb; display: block; }
.sk-et { font-size: .82rem; font-weight: 700; color: #0b1530; }
.sk-ec { font-size: .66rem; color: #6b7a90; margin-top: 8px; }
.sk-ep { font-size: .62rem; color: #8b96a8; margin-top: 10px; }
.st-key-uc_sk_profile .stButton, .st-key-uc_sk_profile [data-testid="stButton"] { width: 100%; }
.st-key-ubg_sk_edit button { width: 100%; min-height: 46px; }
</style>
"""


@st.dialog("Edit contact details")
def edit_profile_dialog():
    p = me.profile()
    st.caption("Name, job title and department are maintained by HR.")
    with st.form("profile_form", border=False):
        values = {key: st.text_input(label, value=p[key]) for key, label in CONTACT}
        ok = st.form_submit_button("Save changes", type="primary", use_container_width=True)
    if ok and attempt(me.update_profile, **{k: v.strip() for k, v in values.items()}):
        st.rerun()


@st.dialog("Change password")
def password_dialog():
    with st.form("password_form", border=False):
        current = st.text_input("Current password", type="password")
        new = st.text_input("New password", type="password", help="At least 8 characters with a letter and a number")
        again = st.text_input("Repeat new password", type="password")
        ok = st.form_submit_button("Change password", type="primary", use_container_width=True)
    if ok:
        if new != again:
            st.error("The new passwords do not match.")
        elif attempt(me.change_password, current, new):
            st.success("Your password has been changed.")


@st.dialog("Edit professional summary")
def edit_summary_dialog():
    with st.form("summary_form", border=False):
        text = st.text_area("Summary", value=me.profile()["summary"], height=180, max_chars=4000)
        ok = st.form_submit_button("Save", type="primary", use_container_width=True)
    if ok and attempt(me.update_profile, summary=text.strip()):
        st.rerun()


@st.dialog("Add skill or tool")
def add_skill_dialog():
    with st.form("skill_form", border=False):
        kind = st.radio("Type", ["Skill", "Tool"], horizontal=True)
        name = st.text_input("Name", placeholder="e.g. Accessibility", max_chars=100)
        level = st.select_slider("Proficiency", list(LEVELS), value=3, format_func=LEVELS.get)
        years = st.number_input("Years of experience", min_value=0.0, max_value=60.0, value=1.0, step=0.5)
        ok = st.form_submit_button("Add", type="primary", use_container_width=True)
    if ok:
        if not name.strip():
            st.error("Enter a name.")
        elif attempt(me.add_skill, kind, name.strip(), level, years):
            st.rerun()


@st.dialog("Add experience")
def add_exp_dialog():
    with st.form("exp_form", border=False):
        title = st.text_input("Role", max_chars=100)
        company = st.text_input("Company", max_chars=200)
        c1, c2 = st.columns(2)
        low = date(1960, 1, 1)
        start = c1.date_input("From", value=None, min_value=low, max_value=date.today())
        end = c2.date_input("To (empty = current)", value=None, min_value=low, max_value=date.today())
        desc = st.text_area("Description", height=90)
        ok = st.form_submit_button("Add", type="primary", use_container_width=True)
    if ok:
        if not title.strip() or not company.strip() or not start:
            st.error("Role, company and start date are required.")
        elif attempt(me.add_experience, title.strip(), company.strip(), start, end, desc.strip()):
            st.rerun()


@st.dialog("Add certification")
def add_cert_dialog():
    with st.form("cert_form", border=False):
        name = st.text_input("Certification", max_chars=200)
        issuer = st.text_input("Issued by", max_chars=200)
        c1, c2 = st.columns(2)
        issued = c1.date_input("Issue date", value=None, min_value=date(1960, 1, 1), max_value=date.today())
        expires = c2.date_input("Expiry date", value=None, min_value=date(1960, 1, 1), max_value=date(2100, 1, 1))
        credential = st.text_input("Credential ID", max_chars=100)
        ok = st.form_submit_button("Add", type="primary", use_container_width=True)
    if ok:
        if not name.strip() or not issuer.strip():
            st.error("Name and issuer are required.")
        elif attempt(me.add_certification, name.strip(), issuer.strip(), issued, expires, credential.strip()):
            st.rerun()


@st.dialog("Remove from CV")
def remove_dialog():
    options = {}
    for s in me.skills():
        options[f'Skill · {s["name"]}'] = (me.remove_skill, "Skill", s["id"])
    for t in me.tools():
        options[f'Tool · {t["name"]}'] = (me.remove_skill, "Tool", t["id"])
    for e in me.experience():
        options[f'Experience · {e["designation"]}, {e["company_name"]} ({e["start_date"]})'] = (me.remove_experience, e["id"])
    for c in me.certifications():
        options[f'Certification · {c["name"]} (#{c["id"]})'] = (me.remove_certification, c["id"])
    if not options:
        st.info("There is nothing to remove yet.")
        return
    choice = st.selectbox("Entry", list(options))
    if st.button("Remove", type="primary", use_container_width=True, key="sk_remove_ok"):
        fn, *args = options[choice]
        if attempt(fn, *args):
            st.rerun()


def _period(a, b) -> str:
    return f'{a} – {b or "Present"}'


def _cv_text(p: dict) -> str:
    def block(title, lines):
        return f"{title}\n" + ("\n".join(lines) or "-") + "\n\n"
    return (f"{p['name']}\n{p['title']} · {p['dept']}\nEmployee ID: {p['emp_id']} · {p['email']}\n\n"
            + block("SUMMARY", [p["summary"]] if p["summary"] else [])
            + block("SKILLS", [f'- {s["name"]} ({LEVELS[s["level"]]})' for s in me.skills()])
            + block("TOOLS", [f'- {t["name"]} ({LEVELS[t["level"]]})' for t in me.tools()])
            + block("EXPERIENCE", [f'- {p["title"]} | PeopleHub | {_period(p["join_date"], None)}']
                    + [f'- {e["designation"]} | {e["company_name"]} | {_period(e["start_date"], e["end_date"])}' for e in me.experience()])
            + block("CERTIFICATIONS", [f'- {c["name"]} | {c["issuing_organization"]} | {c["issue_date"] or ""}' for c in me.certifications()])
            + block("PROJECTS", [f'- {x["project_name"]}' + (f' | {x["role"]}' if x["role"] else "") for x in me.projects()]))


def _timeline(items) -> str:
    return "".join(
        f'<div class="sk-exp"><div class="sk-dotw"><div class="sk-dot"><i></i></div></div><div>'
        f'<div class="sk-et">{esc(a)}</div><div class="sk-ec">{esc(b)}</div><div class="sk-ep">{esc(c)}</div></div></div>' for a, b, c in items)


def _section(key: str, title: str, sub: str, body: str, button: str = "", dialog=None) -> None:
    with st.container(key=f"uc_sk_{key}"):
        with st.container(horizontal=True, key=f"uchead_sk{key}", vertical_alignment="top"):
            st.markdown(card_title(title, sub), unsafe_allow_html=True)
            if button and st.button(button, key=f"ubl_sk_{key}"):
                dialog()
        st.markdown(f'<div class="u">{body}</div>', unsafe_allow_html=True)


def _chips(items) -> str:
    chips = "".join(f'<span class="sk-chip" title="{LEVELS[s["level"]]}">{esc(s["name"])} · {LEVELS[s["level"]]}</span>' for s in items)
    return f'<div class="sk-chips">{chips}</div>' if chips else '<div class="u-empty">Nothing added yet.</div>'


def render_skills():
    ensure_state()
    inject_css(EXTRA_CSS)
    p = me.profile()
    initials = "".join(w[0] for w in p["name"].split()[:2]).upper()
    years = max((date.today() - p["join_date"]).days, 0) / 365.25 + p["prior"]

    with page_head("CV & Skills", "Keep your professional profile and expertise up to date."):
        st.download_button("↓  Export CV", data=_cv_text(p), file_name=f'{p["name"].lower().replace(" ", "-")}-cv.txt', key="ubg_sk_export")
        if st.button("Remove entry", key="ubg_sk_remove"):
            remove_dialog()

    left, right = st.columns([24, 76], gap="medium")
    with left:
        with st.container(key="uc_sk_profile"):
            st.markdown(compact(f"""
            <div class="u sk-prof"><div class="sk-avatar">{esc(initials)}</div>
            <h3 class="sk-name">{esc(p["name"])}</h3><p class="sk-role">{esc(p["title"])}</p>
            <span class="u-pill p-info sk-dept">{esc(p["dept"])}</span>
            <div class="sk-facts"><div><small>EXPERIENCE</small><b>{years:.1f} years</b></div>
            <div><small>EMPLOYEE ID</small><b>{esc(p["emp_id"])}</b></div></div></div>
            """), unsafe_allow_html=True)
            if st.button("Edit contact details", key="ubg_sk_edit", use_container_width=True):
                edit_profile_dialog()
            if st.button("Change password", key="ubg_sk_pwd", use_container_width=True):
                password_dialog()

    with right:
        summary = esc(p["summary"]) or "Add a short summary of your work and strengths."
        _section("sum", "Professional summary", "", f'<p class="sk-sum">{summary}</p>', "Edit", edit_summary_dialog)
        _section("skills", "Skills & expertise", "Skills help teams find you for relevant projects", _chips(me.skills()), "＋ Add skill or tool", add_skill_dialog)
        _section("tools", "Tools & technologies", "", _chips(me.tools()))
        _section("exp", "Experience", "", _timeline(
            [(p["title"], "PeopleHub", _period(p["join_date"], None))]
            + [(e["designation"], e["company_name"], _period(e["start_date"], e["end_date"])) for e in me.experience()]), "＋ Add", add_exp_dialog)
        _section("cert", "Certifications", "", _timeline(
            [(c["name"], c["issuing_organization"], c["issue_date"] or "") for c in me.certifications()]) or '<div class="u-empty">Nothing added yet.</div>',
            "＋ Add", add_cert_dialog)
        _section("proj", "Projects", "Assigned by HR", _timeline(
            [(x["project_name"], x["role"] or "Team member", x["responsibilities"] or "") for x in me.projects()]) or '<div class="u-empty">You are not on a project team yet.</div>')
