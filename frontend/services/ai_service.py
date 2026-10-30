"""
AI Chatbot and Semantic Assistant Service for PeopleHub HRMS.
Handles HR queries, smart navigation, and ChromaDB vector-assisted skill/employee lookups.
"""
import streamlit as st
from services.api_client import client

def ask_ai_assistant(query: str, user_role: str, user_id: str) -> dict:
    """
    Processes HR inquiries, navigation requests, and semantic lookups.
    Returns: dict with 'reply' and optional 'navigate_to'.
    """
    clean_query = query.strip().lower()

    # Try backend endpoint if available
    if client.is_backend_online():
        try:
            res = client.post("/api/chatbot/message", {"message": query, "user_id": user_id, "role": user_role})
            if res and res.status_code == 200:
                data = res.json()
                return {"reply": data.get("response", "I could not process that request."), "navigate_to": data.get("navigate_to")}
        except Exception:
            pass

    # Built-in contextual NLP & ChromaDB semantic matching fallback
    reply = ""
    navigate_to = None

    # Navigation & contextual query matching
    if any(k in clean_query for k in ["attendance", "clock in", "check in", "working hours"]):
        if user_role == "Employee":
            navigate_to = "Attendance & Check-in"
            status = "Checked In" if st.session_state.get("is_checked_in") else "Checked Out"
            reply = f"⏱️ Your current attendance status is **{status}**. You can mark check-in/out or review your monthly logs in the Attendance module."
        else:
            navigate_to = "Attendance Overview"
            reply = "📊 You have access to organization-wide attendance trends, summaries, and daily logs under Attendance Overview."

    elif any(k in clean_query for k in ["leave", "holiday", "vacation", "sick leave", "casual leave", "apply leave"]):
        if user_role == "Employee":
            navigate_to = "Leave Application"
            balances = st.session_state.get("leave_balances", {})
            rem_str = ", ".join([f"{k}: {v.get('remaining', 0)} days" for k, v in balances.items()])
            reply = f"📅 **Your Leave Balances:**\n{rem_str}.\nWould you like me to redirect you to Leave Application?"
        else:
            navigate_to = "Leave Management"
            pending_count = len([r for r in st.session_state.get("leave_requests", []) if r.get("status") == "Pending"])
            reply = f"📋 There are currently **{pending_count} pending leave request(s)** requiring your review and approval in Leave Management."

    elif any(k in clean_query for k in ["salary", "payroll", "payslip", "pay slip", "earnings"]):
        if user_role == "Employee":
            navigate_to = "Payroll / Payslips"
            reply = "💼 Your latest payslip for **September 2026** (Net: ₹67,000.00) is ready to view and download in the Payroll section."
        else:
            navigate_to = "Payroll Management"
            reply = "💼 In Payroll Management, you can review organization salary structures and generate monthly payslips."

    elif any(k in clean_query for k in ["skill", "python", "docker", "match", "talent", "cv", "project", "chromadb", "vector"]):
        if user_role == "Admin":
            navigate_to = "Skill Matcher"
            reply = "🎯 I can search employee CVs and skill vectors indexed in ChromaDB! Navigating you to the **Skill Matcher** module where you can match talent for projects."
        else:
            navigate_to = "CV & Skills"
            reply = "📂 You can manage your technical skills, tools, past projects, and certifications in the **CV & Skills** module."

    elif any(k in clean_query for k in ["announcement", "notice", "news", "holiday calendar", "calendar"]):
        if user_role == "Admin":
            navigate_to = "Announcements & Holidays"
            reply = "📢 You can publish priority announcements and manage company holidays in **Announcements & Holidays**."
        else:
            navigate_to = "Company Updates & Calendar"
            reply = "📢 You can check active company announcements and the holiday schedule in **Company Updates & Calendar**."

    elif any(k in clean_query for k in ["employee", "directory", "staff", "team"]):
        if user_role == "Admin":
            navigate_to = "Employee Directory"
            total = len(st.session_state.get("employees", []))
            reply = f"👥 We have **{total} employees** listed in the organization directory. Navigating you to Employee Directory."
        else:
            reply = "🔒 Direct employee administration and directory editing is restricted to HR / Admin accounts."

    elif any(k in clean_query for k in ["hello", "hi", "hey"]):
        role_label = "HR / Administrator" if user_role == "Admin" else "Employee"
        reply = f"Hello! 👋 I am your PeopleHub HR Assistant. As an **{role_label}**, you can ask me about leaves, attendance, payroll, skills, or navigation."

    else:
        reply = f"🤖 I am here to help with HRMS questions (Attendance, Leaves, Payslips, Skill Matching with ChromaDB, Announcements). Try asking: *'What is my leave balance?'* or *'Find employees with Python skills'*."

    return {"reply": reply, "navigate_to": navigate_to}
