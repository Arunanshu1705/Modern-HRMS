"""
HR / Admin > Announcements and Holidays.
Everything published here shows up in the Employee portal.
"""
import calendar
from datetime import date

import streamlit as st

from services.api_client import attempt
from utils import store
from utils.admin_layout import abtn, act, acts, admin_head, open_dialog, run_dialogs
from utils.ui import card_title, esc

CATEGORIES = ["Company", "HR", "Events", "Important"]
CAT_PILL = {"Company": "p-info", "Important": "p-bad", "Events": "p-warn", "HR": "p-ok"}
HOLIDAY_TYPES = ["Public Holiday", "National Holiday", "Company Holiday", "Optional Holiday"]


def _fmt(d) -> str:
    return f"{d:%B} {d.day}, {d.year}"


def _del_ann(aid: int) -> None:
    store.delete_announcement(aid)


def render_admin_announcements():
    admin_head("Company Announcements", "Publish updates to employees and manage company communications.")
    left, right = st.columns([1, 1.2], gap="medium")
    with left:
        with st.container(key="uc_an_form"):
            st.markdown(card_title("Create announcement", "Published updates appear in both portals"), unsafe_allow_html=True)
            with st.form(f"ann_form_{st.session_state.get('ann_n', 0)}", border=False):
                c1, c2 = st.columns([1, 1.2])
                cat = c1.selectbox("Category", CATEGORIES)
                title = c2.text_input("Title", placeholder="Announcement title", max_chars=200)
                body = st.text_area("Message", placeholder="Write the update employees should see...", height=110)
                with st.container(horizontal=True, key="afoot_ann"):
                    ok = st.form_submit_button("Publish Announcement", type="primary")
            if ok:
                if not title.strip() or not body.strip():
                    st.error("Add a title and a message before publishing.")
                elif attempt(store.add_announcement, cat, title, body):
                    st.session_state["ann_n"] = st.session_state.get("ann_n", 0) + 1  # empty form
                    st.rerun()
    with right:
        with st.container(key="uc_an_list"):
            items = store.announcements()
            with st.container(horizontal=True, key="uchead_anlist", vertical_alignment="top"):
                st.markdown(card_title("Published announcements", "Visible to HR/Admin and all employees"), unsafe_allow_html=True)
                st.markdown(f'<div class="u"><span class="a-count">{len(items)} published</span></div>', unsafe_allow_html=True)
            if not items:
                html = '<div class="a-empty">No new announcements published yet.</div>'
            else:
                html = "".join(
                    f'<div class="a-ann"><div class="h"><span class="u-pill {CAT_PILL.get(a["cat"], "p-info")}">{esc(a["cat"].upper())}</span>'
                    f'<em>{a["date"]:%b} {a["date"].day}, {a["date"].year}</em>{abtn(f"ann_del_{a["id"]}", "Delete", "bad")}</div>'
                    f'<b class="t">{esc(a["title"])}</b><p class="b">{esc(a["body"])}</p></div>' for a in items)
            st.markdown(f'<div class="u">{html}</div>', unsafe_allow_html=True)
    with acts():
        for a in store.announcements():
            act(f"ann_del_{a['id']}", _del_ann, a["id"])


# ======================================================================================
# Holidays
# ======================================================================================
def _del_hol(hid: int) -> None:
    store.delete_holiday(hid)


@st.dialog("Edit holiday")
def edit_holiday_dialog(hid):
    h = next((x for x in store.holidays() if x["id"] == hid), None)
    if not h:
        st.warning("This holiday no longer exists.")
        return
    with st.form(f"hol_edit_{hid}", border=False):
        name = st.text_input("Holiday name", value=h["name"])
        when = st.date_input("Date", value=h["date"], format="DD-MM-YYYY")
        types = HOLIDAY_TYPES if h["type"] in HOLIDAY_TYPES else [*HOLIDAY_TYPES, h["type"]]
        typ = st.selectbox("Holiday type", types, index=types.index(h["type"]))
        yearly = st.checkbox("Repeats every year", value=h["yearly"])
        ok = st.form_submit_button("Save changes", type="primary", use_container_width=True)
    if ok:
        if not name.strip():
            st.error("Holiday name is required.")
        elif attempt(store.update_holiday, hid, name, typ, when, yearly):
            st.rerun()


def render_admin_holidays():
    admin_head("Holiday Management", "Maintain the company holiday calendar shared with employees.")
    left, right = st.columns([0.9, 1.6], gap="medium")
    with left:
        with st.container(key="uc_ah_form"):
            st.markdown(card_title("Add holiday", "Updates are shared with the employee holiday calendar"), unsafe_allow_html=True)
            with st.form(f"hol_form_{st.session_state.get('hol_n', 0)}", border=False):
                c1, c2 = st.columns(2)
                name = c1.text_input("Holiday name", placeholder="Holiday name")
                when = c2.date_input("Date", value=date.today(), format="DD-MM-YYYY")
                typ = st.selectbox("Holiday type", HOLIDAY_TYPES)
                yearly = st.checkbox("Repeats every year")
                with st.container(horizontal=True, key="afoot_hol"):
                    ok = st.form_submit_button("Add Holiday", type="primary")
            if ok:
                if not name.strip():
                    st.error("Holiday name is required.")
                elif attempt(store.add_holiday, name, typ, when, yearly):
                    st.session_state["hol_n"] = st.session_state.get("hol_n", 0) + 1  # empty form
                    st.rerun()
    with right:
        with st.container(key="uc_ah_list"):
            hols = sorted(store.holidays(), key=lambda h: (h["date"].month, h["date"].day, h["date"].year))
            st.markdown(card_title("Company holiday calendar", f'{len(hols)} holiday{"s" if len(hols) != 1 else ""} configured'), unsafe_allow_html=True)
            rows = ""
            for h in hols:
                d = h["date"]
                when_text = f"Every {d:%B} {d.day}" if h["yearly"] else _fmt(d)
                rows += (f'<div class="a-row"><div class="a-hdate"><b>{d.day:02d}</b><span>{calendar.month_abbr[d.month].upper()}</span></div>'
                         f'<div class="mid"><b class="t">{esc(h["name"])}</b><span class="s">{esc(h["type"])} · {when_text}</span></div>'
                         f'<span class="a-acts">{abtn(f"hol_edit_{h["id"]}", "Edit")}{abtn(f"hol_del_{h["id"]}", "Delete", "bad")}</span></div>')
            if not rows:
                rows = '<div class="a-empty">No holidays configured yet.</div>'
            st.markdown(f'<div class="u" style="margin-top:8px">{rows}</div>', unsafe_allow_html=True)
    with acts():
        for h in store.holidays():
            act(f"hol_edit_{h['id']}", open_dialog, "edit", h["id"])
            act(f"hol_del_{h['id']}", _del_hol, h["id"])
    run_dialogs({"edit": edit_holiday_dialog})
