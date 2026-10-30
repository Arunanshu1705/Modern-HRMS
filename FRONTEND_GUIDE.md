# PeopleHub HRMS - Frontend Architecture & Quick Guide

This frontend is designed to be **clean, compact, modular, and easy to explain** for project presentations, viva evaluations, and daily development.

---

## 📁 Clean Folder Structure

```
Modern-HRMS/
│
├── frontend/
│   ├── app.py                     # Main router: initializes state & routes to views
│   │
│   ├── components/                # Reusable UI widgets
│   │   ├── sidebar.py             # Role-based sidebar menu & logout
│   │   ├── header.py              # Page header banner with role & user badge
│   │   └── chatbot_widget.py      # AI Chatbot popup widget (SRS Module #10)
│   │
│   ├── views/                     # All portal screen views
│   │   ├── auth_view.py           # Role-based login page (SRS Module #1)
│   │   │
│   │   ├── employee/              # 👤 Employee Portal Pages
│   │   │   ├── dashboard.py       # Metrics, quick shortcuts & announcements
│   │   │   ├── attendance.py      # Punch in/out & monthly logs (SRS Module #3)
│   │   │   ├── leave.py           # Leave quotas & apply form (SRS Module #4)
│   │   │   ├── payroll.py         # Salary breakdown & payslip download (SRS Module #5)
│   │   │   ├── skills.py          # CV & skills indexed in ChromaDB (SRS Module #6)
│   │   │   └── updates.py         # Announcements & holiday calendar (SRS Modules #7 & #8)
│   │   │
│   │   └── admin/                 # 🛠️ HR / Admin Portal Pages
│   │       ├── dashboard.py       # Workforce KPIs & 1-click approvals
│   │       ├── employees.py       # Employee directory & add employee (SRS Module #2)
│   │       ├── attendance_ov.py   # Org attendance trends & logs (SRS Module #3)
│   │       ├── leave_mgmt.py      # Approve/reject leave requests (SRS Module #4)
│   │       ├── payroll_mgmt.py    # Salary structures & generate payslips (SRS Module #5)
│   │       ├── skill_match.py     # ChromaDB Vector Skill Matcher (SRS Module #6)
│   │       ├── announcements.py   # Manage announcements & holidays (SRS Modules #7 & #8)
│   │       └── reports.py         # Exportable reports with CSV download (SRS Module #9)
│   │
│   ├── services/                  # Logic & Services
│   │   ├── auth_service.py        # Login validation (Figma demo credentials)
│   │   ├── ai_service.py          # AI Chatbot NLP & smart navigation
│   │   └── api_client.py          # Backend HTTP client
│   │
│   └── utils/                     # Helpers
│       ├── formatting.py          # CSS styling, currency formatting, badge pills
│       └── session.py             # In-memory session state & data store
│
├── run_app.bat                    # One-click launcher script
└── README.md
```

---

## 🔑 Demo Credentials (Figma Specifications)

### 1. HR / Admin Portal
- **User ID:** `Pabitra` &nbsp;|&nbsp; **Password:** `Pabi`
- **User ID:** `Arunanshu` &nbsp;|&nbsp; **Password:** `Arun`

### 2. Employee Portal
- **User ID:** `PH-2048` &nbsp;|&nbsp; **Password:** `PeopleHub`

*(Quick 1-click login test buttons are also available right on the login screen for rapid testing.)*

---

## ⚡ ChromaDB Integration Points
- **Admin Skill Matcher (`views/admin/skill_match.py`):** Uses ChromaDB vector search concepts to match candidate employees against required skills, tools, and experience with a percentage match ranking.
- **Employee CV & Skills (`views/employee/skills.py`):** Displays real-time vector embedding status for each employee profile.
- **AI Chatbot (`components/chatbot_widget.py`):** Assistant is aware of employee skills, attendance, and leaves.

---

## 🚀 How to Run

1. Open your terminal in the workspace root.
2. Run:
   ```powershell
   streamlit run frontend/app.py
   ```
   *(Or simply double-click `run_app.bat`)*
3. Open [http://localhost:8501](http://localhost:8501) in your browser.
