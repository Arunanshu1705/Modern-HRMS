"""
Employee > CV & Skills page.
Profile card, editable professional summary, skills chips, experience timeline, CV export.
All editing happens through dialogs and is stored in st.session_state.
"""
import streamlit as st

from utils.ui import card_title, compact, ensure_state, esc, icon, inject_css, page_head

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


@st.dialog("Edit profile")
def edit_profile_dialog():
    p = st.session_state.profile
    with st.form("profile_form", border=False):
        name = st.text_input("Full name", value=p["name"])
        title = st.text_input("Job title", value=p["title"])
        dept = st.text_input("Department", value=p["dept"])
        years = st.text_input("Experience", value=p["years"])
        if st.form_submit_button("Save changes", type="primary", use_container_width=True):
            st.session_state.profile.update(name=name.strip() or p["name"], title=title.strip() or p["title"],
                                            dept=dept.strip() or p["dept"], years=years.strip() or p["years"])
            st.rerun()


@st.dialog("Edit professional summary")
def edit_summary_dialog():
    with st.form("summary_form", border=False):
        text = st.text_area("Summary", value=st.session_state.summary, height=180)
        if st.form_submit_button("Save", type="primary", use_container_width=True):
            st.session_state.summary = text.strip()
            st.rerun()


@st.dialog("Add skill")
def add_skill_dialog():
    with st.form("skill_form", clear_on_submit=True, border=False):
        skill = st.text_input("Skill, tool or technology", placeholder="e.g. Accessibility")
        if st.form_submit_button("Add skill", type="primary", use_container_width=True):
            s = skill.strip()
            if s and s.lower() not in [x.lower() for x in st.session_state.skills]:
                st.session_state.skills.append(s)
            st.rerun()


@st.dialog("Add experience")
def add_exp_dialog():
    with st.form("exp_form", clear_on_submit=True, border=False):
        title = st.text_input("Role")
        company = st.text_input("Company · type", placeholder="Company · Full-time")
        period = st.text_input("Period", placeholder="Jan 2019 – Jul 2021")
        if st.form_submit_button("Add", type="primary", use_container_width=True) and title.strip():
            st.session_state.experience.append({"title": title.strip(), "company": company.strip(), "period": period.strip()})
            st.rerun()


def _cv_text() -> str:
    p = st.session_state.profile
    exp = "\n".join(f"- {e['title']} | {e['company']} | {e['period']}" for e in st.session_state.experience)
    return (f"{p['name']}\n{p['title']} · {p['dept']}\nEmployee ID: {p['emp_id']} · Experience: {p['years']}\n\n"
            f"SUMMARY\n{st.session_state.summary}\n\nSKILLS\n{', '.join(st.session_state.skills)}\n\nEXPERIENCE\n{exp}\n")


def render_skills():
    ensure_state()
    inject_css(EXTRA_CSS)
    p = st.session_state.profile
    initials = "".join(w[0] for w in p["name"].split()[:2]).upper()

    with page_head("CV & Skills", "Keep your professional profile and expertise up to date."):
        st.download_button("↓  Export CV", data=_cv_text(), file_name="john-carter-cv.txt", key="ubp_sk_export")

    left, right = st.columns([21, 79], gap="medium")

    with left:
        with st.container(key="uc_sk_profile"):
            st.markdown(compact(f"""
            <div class="u sk-prof"><div class="sk-avatar">{esc(initials)}</div>
            <h3 class="sk-name">{esc(p["name"])}</h3><p class="sk-role">{esc(p["title"])}</p>
            <span class="u-pill p-info sk-dept">{esc(p["dept"])}</span>
            <div class="sk-facts"><div><small>EXPERIENCE</small><b>{esc(p["years"])}</b></div>
            <div><small>EMPLOYEE ID</small><b>{esc(p["emp_id"])}</b></div></div></div>
            """), unsafe_allow_html=True)
            if st.button("Edit profile", key="ubg_sk_edit", use_container_width=True):
                edit_profile_dialog()

    with right:
        with st.container(key="uc_sk_summary"):
            with st.container(horizontal=True, key="uchead_sksum", vertical_alignment="top"):
                st.markdown(card_title("Professional summary"), unsafe_allow_html=True)
                if st.button("Edit", key="ubl_sk_sum"):
                    edit_summary_dialog()
            st.markdown(f'<div class="u"><p class="sk-sum">{esc(st.session_state.summary)}</p></div>', unsafe_allow_html=True)

        with st.container(key="uc_sk_skills"):
            with st.container(horizontal=True, key="uchead_sksk", vertical_alignment="top"):
                st.markdown(card_title("Skills & expertise", "Skills help teams find you for relevant projects"), unsafe_allow_html=True)
                if st.button("＋ Add skill", key="ubl_sk_add"):
                    add_skill_dialog()
            chips = "".join(f'<span class="sk-chip">{esc(s)}</span>' for s in st.session_state.skills)
            st.markdown(f'<div class="u"><div class="sk-chips">{chips}</div></div>', unsafe_allow_html=True)

        with st.container(key="uc_sk_exp"):
            with st.container(horizontal=True, key="uchead_skexp", vertical_alignment="top"):
                st.markdown(card_title("Experience"), unsafe_allow_html=True)
                if st.button("＋ Add", key="ubl_sk_exp"):
                    add_exp_dialog()
            items = "".join(
                f'<div class="sk-exp"><div class="sk-dotw"><div class="sk-dot"><i></i></div></div><div>'
                f'<div class="sk-et">{esc(e["title"])}</div><div class="sk-ec">{esc(e["company"])}</div>'
                f'<div class="sk-ep">{esc(e["period"])}</div></div></div>'
                for e in st.session_state.experience)
            st.markdown(f'<div class="u">{items}</div>', unsafe_allow_html=True)


render_employee_skills = render_skills
