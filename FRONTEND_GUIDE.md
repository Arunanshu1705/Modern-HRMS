# PeopleHub HRMS - Frontend Guide

The frontend is a Streamlit app. It holds no data of its own: every page reads from and writes to the FastAPI
backend, so start the backend first (see [README.md](README.md)).

## Folder structure

```
frontend/
├── app.py                     # Routing: sign-in -> employee portal or HR portal, error handling
├── components/
│   └── chatbot_widget.py      # AI assistant: page, floating widget, HR version
├── services/
│   ├── api_client.py          # fetch() / send(), short cache, error messages
│   └── auth_service.py        # Sign in, register, sign out, expired sessions
├── utils/
│   ├── me.py                  # Employee portal data (own records only)
│   ├── store.py               # HR portal data
│   ├── layout.py              # Employee sidebar, top bar, notifications
│   ├── admin_layout.py        # HR sidebar, top bar, table buttons, CSV
│   └── ui.py                  # Icons, CSS, cards, tables, charts
└── views/
    ├── auth_view.py           # Public home page: sign in / register
    ├── employee/              # dashboard, attendance, leave, payroll, skills, updates
    └── admin/                 # dashboard, employees, attendance_ov, leave_mgmt, payroll_mgmt,
                               # skill_match, announcements, reports
```

## How a page works

- **Reading:** a view calls a function in `utils/me.py` or `utils/store.py`, which calls `fetch()`. Results are
  cached for 15 seconds per browser session, because Streamlit reruns the page on every click.
- **Writing:** `send()` drops that cache, so the page shows the change at once.
- **Errors:** button callbacks are wrapped in `guarded()` (message as a toast), forms and dialogs use `attempt()`
  (message in place). Anything else is caught in `app.py`.
- **Buttons inside tables:** HTML tables cannot hold Streamlit buttons, so `abtn("key", "Label")` draws a span
  and `act("key", callback)` registers the hidden button it presses.

## Skill matching

A project can list required skills and useful tools. The backend scores every employee: a requirement counts
fully when the level and years are met, half when the skill is present below them, and mandatory requirements
weigh double. The HR Projects page sorts candidates by that score.

## Search by description

`views/admin/skill_match.py` calls `store.search_by_description()`, which uses ChromaDB on the backend
(`app/services/cv_search.py`). Each CV entry is embedded separately; a person's similarity is that of their closest
entry, and the cards show up to three entries as the reason. The skill, experience and tool filters still apply.

Demo accounts are listed in [README.md](README.md#demo-accounts).
