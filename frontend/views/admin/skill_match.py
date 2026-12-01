"""
HR / Admin > Projects ("Project Staffing"). Create projects with required skills, pick one, filter
employees by skill / experience / tool, or search their CVs by description, and add the best matches to the project team.
"""
from datetime import date, timedelta

import streamlit as st

from services.api_client import ApiError, attempt
from utils import store
from utils.admin_layout import abtn, act, acts, admin_head, initials, open_dialog, run_dialogs
from utils.ui import card_title, compact, esc

EXTRA_CSS = """
<style>
[class*="st-key-aprj_head"] { align-items: center !important; margin-bottom: 0 !important; width: 100% !important; justify-content: space-between !important; }
.u .a-ph { font-size: 1.02rem !important; font-weight: 600 !important; color: #0b1530 !important; } .u .a-ps { font-size: .66rem !important; color: #7f93b2 !important; margin-top: 8px !important; }
[class*="st-key-uc_ap_"] { padding: 26px 24px; }
.st-key-aprj_close button { min-height: 34px; padding: 0 14px !important; border: none !important; background: #f4f6fa !important; color: #64748b !important; box-shadow: none; border-radius: 8px !important; }
.st-key-aprj_close button p { font-size: .66rem !important; font-weight: 600 !important; color: #64748b !important; }
.st-key-aprj_close { flex: 0 0 auto !important; width: auto !important; }
</style>
"""
EXP_OPTS = {"Any experience": 0, "1+ years": 1, "3+ years": 3, "5+ years": 5, "7+ years": 7}
STATUSES = ["Planning", "Active", "Pending", "Completed"]
STATUS_TONE = {"Active": ("#e3f8ee", "#0e9f6e"), "Pending": ("#fff3dc", "#d97706"), "Planning": ("#e8f0ff", "#2563eb"), "Completed": ("#f1f4f9", "#64748b")}
BAR = {"blue": "#2563eb", "amber": "#f59e0b", "green": "#10b981"}


def _fmt(d: date | None) -> str:
    return f"{d:%b} {d.day}, {d.year}" if d else "Not set"


def _select(name: str) -> None:
    st.session_state["pj_staff"] = name


def _toggle(eid: int) -> None:
    p = next((x for x in store.projects() if x["name"] == st.session_state.get("pj_staff")), None)
    if p:
        store.toggle_member(p["id"], eid)


@st.dialog("Edit project")
def edit_dialog(pid):
    p = next((x for x in store.projects() if x["id"] == pid), None)
    if not p:
        st.warning("This project no longer exists.")
        return
    with st.form(f"prj_edit_{pid}", border=False):
        status = st.selectbox("Status", STATUSES, index=STATUSES.index(p["status"]) if p["status"] in STATUSES else 0)
        progress = st.slider("Progress (%)", 0, 100, p["progress"])
        deadline = st.date_input("Target deadline", value=p["deadline"] or date.today() + timedelta(days=30), format="DD-MM-YYYY")
        desc = st.text_area("Description", value=p["desc"])
        ok = st.form_submit_button("Save changes", type="primary", use_container_width=True)
    if ok and attempt(store.update_project, pid, status, progress, deadline, desc):
        st.rerun()
    if st.button("Archive project", key=f"prj_del_{pid}", use_container_width=True) and attempt(store.delete_project, pid):
        st.rerun()


def _clear_search() -> None:
    st.session_state["pj_desc"] = ""
    st.session_state.pop("pj_results", None)


def _search_box() -> None:
    """Search by description. Results stay until cleared, so adding people keeps the list."""
    s = st.session_state
    with st.container(key="uc_ap_search"):
        st.markdown(card_title("Search by description", "Describe who you need in your own words. CVs are compared by meaning, not exact keywords"), unsafe_allow_html=True)
        with st.form("prj_search", border=False):
            c1, c2 = st.columns([6, 1], vertical_alignment="bottom")
            text = c1.text_input("Description", key="pj_desc", max_chars=500, label_visibility="collapsed",
                                 placeholder="e.g. someone who can design mobile app screens")
            ok = c2.form_submit_button("Search", type="primary", use_container_width=True)
        if ok:
            if len(text.strip()) < 3:
                st.error("Describe who you are looking for.")
            else:
                try:
                    with st.spinner("Searching CVs..."):
                        s["pj_results"] = (text.strip(), store.search_by_description(text.strip()))
                except ApiError as exc:
                    s.pop("pj_results", None)
                    if exc.status == 401:
                        raise
                    st.error(str(exc))
        if "pj_results" in s:
            query, hits = s["pj_results"]
            c1, c2 = st.columns([6, 1], vertical_alignment="center")
            c1.markdown(f'<div class="u"><p class="a-ps" style="margin-top:0 !important">{len(hits)} result{"s" if len(hits) != 1 else ""} for “{esc(query)}”. '
                        'The filters below still apply.</p></div>', unsafe_allow_html=True)
            c2.button("Clear", key="ubg_prj_clear", on_click=_clear_search, use_container_width=True)


def _show_form(flag: bool) -> None:
    st.session_state["pj_form"] = flag


def _project_cards(selected: str) -> str:
    out = ""
    for p in store.projects():
        sel = p["name"] == selected
        tone = BAR.get(p["tone"], "#2563eb")
        bg, fg = STATUS_TONE.get(p["status"], STATUS_TONE["Planning"])
        names = ", ".join(p["team"])
        avs = "".join(f"<i>{esc(initials(n))}</i>" for n in p["team"][:4])
        who = f'<span>{esc(names)}</span>' if p["team"] else '<span class="none">No team members yet</span>'
        btn = (f'<span class="a-btn sel aact aact-pj_sel_{p["id"]}">Selected</span>' if sel else abtn(f'pj_sel_{p["id"]}', "Build team"))
        out += (f'<div class="a-proj{" sel" if sel else ""}"><div class="top"><div class="a-tile t-{p["tone"]}">{esc(initials(p["name"]))}</div>'
                f'<span class="a-st" style="background:{bg};color:{fg}">{esc(p["status"])}</span></div>'
                f'<h3 class="a-pn">{esc(p["name"])}</h3><p class="a-pd">{esc(p["desc"])}</p>'
                f'<div class="a-prog"><span>PROGRESS</span><b>{p["progress"]}%</b></div>'
                f'<div class="a-pbar"><i style="width:{p["progress"]}%;background:{tone}"></i></div>'
                f'<div class="a-team">PROJECT TEAM · {len(p["team"])}</div><div class="a-avs"><div class="st">{avs}</div>{who}</div>'
                f'<div class="a-pf"><div><small>DEADLINE</small><b>{_fmt(p["deadline"])}</b></div><span class="a-acts">{abtn(f"pj_edit_{p['id']}", "Edit")}{btn}</span></div></div>')
    return f'<div class="u"><div class="a-pgrid">{out}</div></div>'


def render_admin_projects():
    s = st.session_state
    st.markdown(compact(EXTRA_CSS), unsafe_allow_html=True)
    admin_head("Project Staffing", "Find the right employees by skill, experience, tools, and technology.")
    projs = store.projects()
    names = [p["name"] for p in projs]
    s.setdefault("pj_staff", names[0] if names else None)
    if s["pj_staff"] not in names and names:
        s["pj_staff"] = names[0]
    s.setdefault("pj_form", False)

    with st.container(horizontal=True, key="aprj_head", vertical_alignment="center"):
        st.markdown(compact(f'<div class="u"><h2 class="a-ph">{len(projs)} project{"s" if len(projs) != 1 else ""}</h2>'
                            f'<p class="a-ps">Create a project, then build its team below.</p></div>'), unsafe_allow_html=True)
        st.button("＋ Add Project", key="ubp_prj_add", on_click=_show_form, args=(True,))

    if s["pj_form"]:
        with st.container(key="uc_ap_form"):
            with st.container(horizontal=True, key="uchead_apform", vertical_alignment="top"):
                st.markdown(card_title("Create project", "Add the project first, then assign matching employees"), unsafe_allow_html=True)
                st.button("Close", key="aprj_close", on_click=_show_form, args=(False,))
            with st.form("prj_form", border=False):
                c1, c2 = st.columns(2)
                name = c1.text_input("Project name", placeholder="Project name")
                deadline = c2.date_input("Target deadline", value=date.today() + timedelta(days=30), format="DD-MM-YYYY")
                status = st.selectbox("Status", STATUSES[:3])
                skill_names, tool_names = (sorted(c) for c in store.catalogue())
                c3, c4 = st.columns(2)
                need_skills = c3.multiselect("Required skills", skill_names)
                need_tools = c4.multiselect("Useful tools", tool_names)
                desc = st.text_area("Project description", placeholder="Describe the project goals, deliverables, and scope...", height=110)
                with st.container(horizontal=True, key="afoot_proj"):
                    cancel = st.form_submit_button("Cancel")
                    create = st.form_submit_button("Create Project", type="primary")
            if cancel:
                s["pj_form"] = False
                st.rerun()
            if create:
                if not name.strip():
                    st.error("Project name is required.")
                elif name.strip().lower() in [n.lower() for n in names]:
                    st.error("A project with this name already exists.")
                elif attempt(store.add_project, name, desc, status, deadline, need_skills, need_tools):
                    s["pj_staff"], s["pj_form"] = name.strip(), False
                    st.rerun()

    st.markdown(_project_cards(s["pj_staff"]), unsafe_allow_html=True)

    _search_box()
    hits = {h["employee_id"]: h for h in s["pj_results"][1]} if "pj_results" in s else None

    emps = [e for e in store.employees() if e["status"] == "Active"]
    all_skills = sorted({k for e in emps for k in e["skills"]})
    all_tools = sorted({k for e in emps for k in e["tools"]})
    with st.container(key="uc_ap_find"):
        head = st.container(horizontal=True, key="uchead_apfind", vertical_alignment="top")
        c1, c2, c3, c4 = st.columns(4)
        proj_name = c1.selectbox("Project to staff", names, key="pj_staff")
        skill = c2.selectbox("Required skill", ["All"] + all_skills, key="pj_skill")
        exp_lbl = c3.selectbox("Minimum experience", list(EXP_OPTS), key="pj_exp")
        tool = c4.selectbox("Tool / technology", ["All"] + all_tools, key="pj_tool")
        cands = [e for e in emps if (skill == "All" or skill in e["skills"]) and e["exp"] >= EXP_OPTS[exp_lbl] and (tool == "All" or tool in e["tools"])]
        if hits is not None:
            cands = [e for e in cands if e["id"] in hits]
        with head:
            st.markdown(card_title("Find employees for a project", "Select a project, filter employees, then add them to its team"), unsafe_allow_html=True)
            st.markdown(f'<div class="u"><span class="a-count">{len(cands)} match{"es" if len(cands) != 1 else ""}</span></div>', unsafe_allow_html=True)

    project = next((p for p in projs if p["name"] == proj_name), None)
    scores = store.match_scores(project["id"]) if project else {}
    if hits is not None:
        cands.sort(key=lambda e: hits[e["id"]]["similarity"], reverse=True)
    elif scores:
        cands.sort(key=lambda e: scores.get(e["id"], 0), reverse=True)
    if not names:
        st.markdown('<div class="u"><div class="u-card"><div class="u-empty">Create a project to start building a team.</div></div></div>', unsafe_allow_html=True)
    elif not cands:
        st.markdown('<div class="u"><div class="u-card"><div class="u-empty">No available employees match. Try a different description or fewer filters.</div></div></div>', unsafe_allow_html=True)
    else:
        cards = ""
        for e in cands:
            on = project and e["id"] in project["team_ids"]
            match = f' · <b style="color:#0e9f6e">{scores[e["id"]]:.0f}% match</b>' if hits is None and e["id"] in scores else ""
            why = ""
            if hits is not None:
                h = hits[e["id"]]
                why = (f'<div class="lb">SIMILARITY · {h["similarity"]:.0f}%</div><div class="a-chips">'
                       + "".join(f'<i style="background:#e8faf2;color:#0c8a62">{esc(x)}</i>' for x in h["matched_on"]) + "</div>")
            sk = "".join(f"<i>{esc(x)}</i>" for x in e["skills"]) or "<i>—</i>"
            tl = "".join(f'<i class="t">{esc(x)}</i>' for x in e["tools"]) or '<i class="t">—</i>'
            lab = f'Added to {esc(proj_name)}' if on else f'Add to {esc(proj_name)}'
            cards += (f'<div class="a-cand"><div class="hd"><div class="av">{esc(initials(e["name"]))}</div><div><b class="n">{esc(e["name"])}</b>'
                      f'<span class="m">{esc(e["role"])} · {e["exp"]:.1f} years{match}</span></div></div>'
                      f'{why}<div class="lb">SKILLS</div><div class="a-chips">{sk}</div><div class="lb">TOOLS &amp; TECHNOLOGIES</div><div class="a-chips">{tl}</div>'
                      f'<span class="a-add{" on" if on else ""} aact aact-pj_tog_{e["id"]}">{lab}</span></div>')
        st.markdown(f'<div class="u"><div class="a-cgrid">{cards}</div></div>', unsafe_allow_html=True)

    with acts():
        for p in store.projects():
            act(f"pj_sel_{p['id']}", _select, p["name"])
            act(f"pj_edit_{p['id']}", open_dialog, "edit", p["id"])
        for e in emps:
            act(f"pj_tog_{e['id']}", _toggle, e["id"])
    run_dialogs({"edit": edit_dialog})
