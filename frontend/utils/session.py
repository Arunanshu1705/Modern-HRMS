"""
Session state management and default data seeding for PeopleHub HRMS frontend.
Ensures seamless role-based navigation and consistent state across modules.
"""
import streamlit as st
from datetime import datetime, date, timedelta

def init_session():
    """Initializes all necessary session state variables with default data."""
    if "authenticated" not in st.session_state:
        st.session_state.authenticated = False
    if "user_role" not in st.session_state:
        st.session_state.user_role = None
    if "user_id" not in st.session_state:
        st.session_state.user_id = None
    if "user_name" not in st.session_state:
        st.session_state.user_name = None
    if "token" not in st.session_state:
        st.session_state.token = None
    if "current_page" not in st.session_state:
        st.session_state.current_page = "Dashboard"

    # Attendance tracker state for employee
    if "is_checked_in" not in st.session_state:
        st.session_state.is_checked_in = False
    if "check_in_time" not in st.session_state:
        st.session_state.check_in_time = None
    if "today_working_hours" not in st.session_state:
        st.session_state.today_working_hours = 0.0

    # AI Chatbot messages
    if "chat_messages" not in st.session_state:
        st.session_state.chat_messages = [
            {"role": "assistant", "content": "👋 Hello! I am your PeopleHub HR Assistant. How can I help you today?"}
        ]

    # Initialize Seeded In-Memory Datastore if not present
    if "db_initialized" not in st.session_state:
        _seed_mock_database()
        st.session_state.db_initialized = True

def _seed_mock_database():
    """Seeds rich sample data matching the SRS requirements and demo users."""
    today = date.today()

    # 1. Employees Directory
    st.session_state.employees = [
        {
            "id": "PH-2048",
            "name": "Arunanshu Das",
            "role": "Full Stack Engineer",
            "department": "Engineering",
            "email": "arunanshu@peoplehub.com",
            "phone": "+91 9876543210",
            "status": "Active",
            "join_date": "2024-01-15",
            "salary": 75000,
            "address": "Bhubaneswar, Odisha"
        },
        {
            "id": "PH-1001",
            "name": "Pabitra Kumar Pradhan",
            "role": "HR Manager & System Admin",
            "department": "Human Resources",
            "email": "pabitra@peoplehub.com",
            "phone": "+91 9876543211",
            "status": "Active",
            "join_date": "2023-05-10",
            "salary": 85000,
            "address": "Bhubaneswar, Odisha"
        },
        {
            "id": "PH-1002",
            "name": "Deeptesh Muduli",
            "role": "Senior Cloud Architect",
            "department": "Engineering",
            "email": "deeptesh@peoplehub.com",
            "phone": "+91 9876543212",
            "status": "Active",
            "join_date": "2023-08-01",
            "salary": 90000,
            "address": "Cuttack, Odisha"
        },
        {
            "id": "PH-2049",
            "name": "Ananya Sharma",
            "role": "UI/UX Designer",
            "department": "Engineering",
            "email": "ananya@peoplehub.com",
            "phone": "+91 9876543213",
            "status": "Active",
            "join_date": "2024-03-20",
            "salary": 60000,
            "address": "Bangalore, Karnataka"
        },
        {
            "id": "PH-2050",
            "name": "Rajesh Kumar",
            "role": "Financial Analyst",
            "department": "Finance",
            "email": "rajesh@peoplehub.com",
            "phone": "+91 9876543214",
            "status": "Active",
            "join_date": "2023-11-12",
            "salary": 65000,
            "address": "Mumbai, Maharashtra"
        }
    ]

    # 2. Leave Balances for logged-in employee
    st.session_state.leave_balances = {
        "Annual Leave": {"total": 18, "used": 4, "remaining": 14},
        "Sick Leave": {"total": 10, "used": 2, "remaining": 8},
        "Casual Leave": {"total": 8, "used": 1, "remaining": 7},
        "Comp-Off": {"total": 3, "used": 0, "remaining": 3}
    }

    # 3. Leave Requests
    st.session_state.leave_requests = [
        {
            "id": "LR-101",
            "employee_id": "PH-2048",
            "employee_name": "Arunanshu Das",
            "leave_type": "Casual Leave",
            "start_date": str(today + timedelta(days=2)),
            "end_date": str(today + timedelta(days=4)),
            "days": 3,
            "reason": "Attending family function",
            "status": "Pending",
            "applied_on": str(today - timedelta(days=1))
        },
        {
            "id": "LR-102",
            "employee_id": "PH-2049",
            "employee_name": "Ananya Sharma",
            "leave_type": "Sick Leave",
            "start_date": str(today - timedelta(days=5)),
            "end_date": str(today - timedelta(days=4)),
            "days": 2,
            "reason": "Viral Fever",
            "status": "Approved",
            "applied_on": str(today - timedelta(days=6))
        },
        {
            "id": "LR-103",
            "employee_id": "PH-2050",
            "employee_name": "Rajesh Kumar",
            "leave_type": "Annual Leave",
            "start_date": str(today + timedelta(days=10)),
            "end_date": str(today + timedelta(days=14)),
            "days": 5,
            "reason": "Annual Vacation",
            "status": "Pending",
            "applied_on": str(today)
        }
    ]

    # 4. Attendance Records
    st.session_state.attendance_records = [
        {"date": str(today - timedelta(days=i)), "status": "Present", "check_in": "09:05 AM", "check_out": "05:45 PM", "hours": 8.6}
        for i in range(1, 10) if (today - timedelta(days=i)).weekday() < 5
    ]

    # 5. Announcements
    st.session_state.announcements = [
        {
            "id": 1,
            "title": "🎉 Annual Company Hackathon 2026",
            "content": "Get ready for the 48-hour internal PeopleHub Innovation Hackathon scheduled for next month! Great prizes await.",
            "priority": "High",
            "date": "Oct 10, 2026"
        },
        {
            "id": 2,
            "title": "📢 Q3 Performance Reviews & Appraisals",
            "content": "All team leads and employees are requested to submit self-assessment reviews by end of next week.",
            "priority": "Medium",
            "date": "Oct 08, 2026"
        },
        {
            "id": 3,
            "title": "☕ New Wellness Center & Coffee Station",
            "content": "The 3rd floor cafeteria has been upgraded with a new espresso machine and ergonomic quiet zones.",
            "priority": "Low",
            "date": "Oct 05, 2026"
        }
    ]

    # 6. Holidays
    st.session_state.holidays = [
        {"name": "Diwali (Deepavali)", "date": "2026-10-20", "type": "National Gazetted Holiday", "day": "Tuesday"},
        {"name": "Govardhan Puja", "date": "2026-10-21", "type": "Optional Holiday", "day": "Wednesday"},
        {"name": "Guru Nanak Jayanti", "date": "2026-11-24", "type": "National Gazetted Holiday", "day": "Tuesday"},
        {"name": "Christmas Day", "date": "2026-12-25", "type": "Public Holiday", "day": "Friday"},
        {"name": "New Year's Day", "date": "2027-01-01", "type": "Company Holiday", "day": "Friday"}
    ]

    # 7. Skills & CV Data for employee
    st.session_state.employee_skills = [
        {"name": "Python", "category": "Programming", "proficiency": "Expert (5/5)", "experience": "3.5 Years"},
        {"name": "Streamlit & FastApi", "category": "Frameworks", "proficiency": "Advanced (4/5)", "experience": "2.5 Years"},
        {"name": "Docker & Cloud", "category": "DevOps", "proficiency": "Intermediate (3/5)", "experience": "2.0 Years"},
        {"name": "ChromaDB & Vector AI", "category": "AI / Vector DB", "proficiency": "Advanced (4/5)", "experience": "1.5 Years"},
        {"name": "SQL & PostgreSQL", "category": "Databases", "proficiency": "Advanced (4/5)", "experience": "3.0 Years"}
    ]

    st.session_state.employee_projects = [
        {"title": "PeopleHub Modern HRMS", "tech": "Streamlit, FastAPI, ChromaDB, Docker", "role": "Frontend & Integration Engineer", "desc": "Role-based HRMS with attendance, payroll, leave management and AI assistant."},
        {"title": "Automated Talent Search Engine", "tech": "Python, ChromaDB, Vector Embeddings", "role": "Lead Developer", "desc": "Semantic search engine matching job roles to employee CVs and skillsets."}
    ]

    st.session_state.employee_certifications = [
        {"title": "AWS Certified Solutions Architect - Associate", "issuer": "Amazon Web Services", "year": "2025"},
        {"title": "Deep Learning & NLP Specialist", "issuer": "Coursera / DeepLearning.AI", "year": "2024"}
    ]

    # 8. Payroll history for employee
    st.session_state.payroll_history = [
        {"month": "September 2026", "basic": 45000, "hra": 15000, "allowances": 15000, "pf": 4500, "tax": 3500, "net": 67000, "status": "Paid", "payslip_id": "PAY-2026-09"},
        {"month": "August 2026", "basic": 45000, "hra": 15000, "allowances": 15000, "pf": 4500, "tax": 3500, "net": 67000, "status": "Paid", "payslip_id": "PAY-2026-08"},
        {"month": "July 2026", "basic": 45000, "hra": 15000, "allowances": 15000, "pf": 4500, "tax": 3500, "net": 67000, "status": "Paid", "payslip_id": "PAY-2026-07"}
    ]

def get_current_user_name():
    """Returns friendly user display name."""
    if st.session_state.get("user_id") in ["Pabitra"]:
        return "Pabitra Kumar Pradhan"
    if st.session_state.get("user_id") in ["Arunanshu"]:
        return "Arunanshu Das"
    if st.session_state.get("user_id") == "PH-2048":
        return "Arunanshu Das (PH-2048)"
    return st.session_state.get("user_id", "User")
