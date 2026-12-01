import calendar
import logging
import re
from datetime import date, timedelta
from typing import Any, Dict, Optional

from openai import OpenAI
from sqlalchemy.orm import Session

from app.ai.intents import Intent
from app.ai.permissions import has_permission
from app.ai.prompts import INTENT_DETECTION_PROMPT, RESPONSE_GENERATION_PROMPT, SYSTEM_PROMPT
from app.ai.tools import HRMSTools
from app.core.config import settings

logger = logging.getLogger("peoplehub.chatbot")

NO_PERMISSION = (
    "I'm sorry, you don't have permission to perform this action. "
    "Please contact your administrator if you need access to this feature."
)
UNKNOWN_REPLY = (
    "I'm sorry, I can only assist with PeopleHub HRMS-related questions and portal navigation. "
    "Is there something specific about attendance, leave, payroll, or other HRMS features I can help you with?"
)

# Checked in order: the first phrase found in the message wins.
ADMIN_KEYWORDS = [
    (("pending leave", "pending request", "approve leave", "approve the leave"), Intent.APPROVE_LEAVE),
    (("reject leave", "reject the leave"), Intent.REJECT_LEAVE),
    (("create announcement", "publish announcement", "post announcement", "new announcement"), Intent.CREATE_ANNOUNCEMENT),
    (("add holiday", "create holiday", "edit holiday", "delete holiday", "remove holiday", "manage holiday"), Intent.MANAGE_HOLIDAY),
    (("report", "analytics"), Intent.GENERATE_REPORT),
    (("who is absent", "who is late", "attendance overview", "present today", "absent today"), Intent.VIEW_ATTENDANCE),
    (("employee directory", "manage employee", "add employee"), Intent.NAVIGATE_EMPLOYEES),
    (("search employee", "find employee", "search for", "look up", "lookup"), Intent.SEARCH_EMPLOYEES),
]
KEYWORDS = [
    (("apply for leave", "apply leave", "request leave", "apply for", "take leave", "need leave", "time off"), Intent.APPLY_LEAVE),
    (("add certification", "update certification", "certification", "certificate"), Intent.UPDATE_CERTIFICATION),
    (("update skill", "add skill", "my skill"), Intent.UPDATE_SKILLS),
    (("update project", "my project"), Intent.UPDATE_PROJECT),
    (("leave balance", "leave left", "leaves left", "remaining leave", "how many leave", "days left"), Intent.VIEW_LEAVE_BALANCE),
    (("leave history", "leave status", "my leave", "leave request"), Intent.VIEW_LEAVE_HISTORY),
    (("payslip", "pay slip"), Intent.VIEW_PAYSLIP),
    (("salary", "earnings"), Intent.VIEW_SALARY),
    (("payroll",), Intent.VIEW_PAYROLL),
    (("holiday",), Intent.VIEW_HOLIDAYS),
    (("announcement", "news", "company update"), Intent.VIEW_ANNOUNCEMENTS),
    (("attendance", "check in", "check-in", "check out", "check-out", "working hours"), Intent.VIEW_ATTENDANCE),
    (("leave",), Intent.NAVIGATE_LEAVE),
    (("skill", "resume"), Intent.NAVIGATE_CV_SKILLS),
    (("project", "staffing"), Intent.NAVIGATE_CV_SKILLS),
    (("employee", "directory", "headcount"), Intent.NAVIGATE_EMPLOYEES),
    (("report",), Intent.NAVIGATE_REPORTS),
    (("help", "what can you do", "how do i"), Intent.HELP),
]
NAVIGATION_WORDS = ("open ", "go to ", "navigate", "take me to", "show me the page")
NAVIGATION_TARGETS = [
    (("attendance",), Intent.NAVIGATE_ATTENDANCE),
    (("leave",), Intent.NAVIGATE_LEAVE),
    (("payroll", "payslip", "salary"), Intent.NAVIGATE_PAYROLL),
    (("skill", "cv", "project"), Intent.NAVIGATE_CV_SKILLS),
    (("announcement",), Intent.NAVIGATE_ANNOUNCEMENTS),
    (("holiday",), Intent.NAVIGATE_HOLIDAYS),
    (("employee", "directory"), Intent.NAVIGATE_EMPLOYEES),
    (("report",), Intent.NAVIGATE_REPORTS),
]
# Where each intent can be completed in the portal.
PAGES = {
    Intent.VIEW_ATTENDANCE: "attendance",
    Intent.VIEW_LEAVE_BALANCE: "leave",
    Intent.VIEW_LEAVE_HISTORY: "leave",
    Intent.APPLY_LEAVE: "leave",
    Intent.APPROVE_LEAVE: "leave",
    Intent.REJECT_LEAVE: "leave",
    Intent.VIEW_SALARY: "payroll",
    Intent.VIEW_PAYROLL: "payroll",
    Intent.VIEW_PAYSLIP: "payroll",
    Intent.UPDATE_SKILLS: "cv_skills",
    Intent.UPDATE_PROJECT: "cv_skills",
    Intent.UPDATE_CERTIFICATION: "cv_skills",
    Intent.VIEW_HOLIDAYS: "holidays",
    Intent.MANAGE_HOLIDAY: "holidays",
    Intent.VIEW_ANNOUNCEMENTS: "announcements",
    Intent.CREATE_ANNOUNCEMENT: "announcements",
    Intent.SEARCH_EMPLOYEES: "employees",
    Intent.VIEW_EMPLOYEE: "employees",
    Intent.GENERATE_REPORT: "reports",
}
STATIC_REPLIES = {
    Intent.NAVIGATE_ATTENDANCE: "You can check in, check out and view attendance records in the Attendance section.",
    Intent.NAVIGATE_LEAVE: "You can manage leave requests and balances in the Leave section.",
    Intent.NAVIGATE_PAYROLL: "You can view salary details, payroll history and payslips in the Payroll section.",
    Intent.NAVIGATE_CV_SKILLS: "Skills, tools, projects, experience and certifications are in the CV & Skills section.",
    Intent.NAVIGATE_ANNOUNCEMENTS: "Company announcements and updates are in the Announcements section.",
    Intent.NAVIGATE_HOLIDAYS: "The company holiday calendar is in the Holidays section.",
    Intent.NAVIGATE_EMPLOYEES: "You can add, edit and view employee records in the Employees section.",
    Intent.NAVIGATE_REPORTS: "You can create and download HR reports in the Reports section.",
    Intent.UPDATE_PROJECT: "You can review your projects in the CV & Skills section.",
    Intent.UPDATE_CERTIFICATION: "You can add or remove certifications in the CV & Skills section.",
    Intent.CREATE_ANNOUNCEMENT: "Publish an update in the Announcements section and every employee will see it.",
    Intent.MANAGE_HOLIDAY: "Add, edit or remove company holidays in the Holidays section.",
    Intent.HELP: (
        "I can help you with:\n- Opening HRMS sections\n- Attendance, leave balance, leave history, salary and payslips\n"
        "- Applying for leave, for example: apply for sick leave from 2030-01-15 to 2030-01-16 for a medical appointment\n"
        "- Holidays and announcements"
    ),
    Intent.UNKNOWN: UNKNOWN_REPLY,
}


def _has(text: str, phrase: str) -> bool:
    """Phrase match at the start of a word, so "cv" does not match inside another word."""
    return re.search(r"\b" + re.escape(phrase.strip()), text) is not None


def _first(text: str, table) -> Optional[Intent]:
    return next((intent for phrases, intent in table if any(_has(text, p) for p in phrases)), None)


class AIChatbotService:
    """AI chatbot for PeopleHub HRMS. Uses OpenAI when a key is set, otherwise built-in rules."""

    def __init__(self):
        self.client = (
            OpenAI(api_key=settings.OPENAI_API_KEY, timeout=15, max_retries=1)
            if settings.OPENAI_API_KEY else None
        )

    # ---- intent ----
    def _detect_intent(self, user_message: str, user_role: str) -> Intent:
        if not self.client:
            return self._keyword_intent(user_message, user_role)
        try:
            response = self.client.chat.completions.create(
                model=settings.OPENAI_MODEL,
                messages=[
                    {"role": "system", "content": "You are an intent detection system for an HRMS chatbot."},
                    {"role": "user", "content": INTENT_DETECTION_PROMPT.format(
                        user_message=user_message, user_role=user_role)},
                ],
                temperature=0,
                max_tokens=50,
            )
            return Intent((response.choices[0].message.content or "").strip().strip("\"'`.").lower())
        except ValueError:
            return self._keyword_intent(user_message, user_role)
        except Exception as exc:
            logger.warning("OpenAI intent detection failed: %s", exc)
            return self._keyword_intent(user_message, user_role)

    @staticmethod
    def _keyword_intent(user_message: str, user_role: str) -> Intent:
        text = user_message.lower()
        if any(_has(text, w) for w in NAVIGATION_WORDS):
            target = _first(text, NAVIGATION_TARGETS)
            if target:
                return target
        if user_role == "admin":
            found = _first(text, ADMIN_KEYWORDS)
            if found:
                return found
        return _first(text, KEYWORDS) or Intent.UNKNOWN

    # ---- data ----
    @staticmethod
    def _search_text(message: str) -> str:
        text = re.sub(
            r"^.*?\b(?:search(?:\s+for)?|find|look\s*up)\b\s*", "", message.strip(), count=1, flags=re.I
        )
        text = re.sub(r"^(?:for|the|an?|employees?|named|called|with name|\s)+\b", "", text, flags=re.I)
        return text.strip(" ?.!\"'")

    def _collect(self, intent: Intent, message: str, tools: HRMSTools) -> Optional[Dict[str, Any]]:
        if intent == Intent.VIEW_ATTENDANCE:
            if tools.user_role == "admin" and "my" not in message.lower().split():
                return tools.get_attendance_overview()
            return tools.get_my_attendance()
        if intent in (Intent.SEARCH_EMPLOYEES, Intent.VIEW_EMPLOYEE):
            return tools.search_employees(self._search_text(message))
        getter = {
            Intent.VIEW_LEAVE_BALANCE: tools.get_my_leave_balance,
            Intent.VIEW_LEAVE_HISTORY: tools.get_my_leave_history,
            Intent.VIEW_SALARY: tools.get_my_salary,
            Intent.VIEW_PAYROLL: tools.get_my_payroll,
            Intent.VIEW_PAYSLIP: tools.get_my_payroll,
            Intent.VIEW_HOLIDAYS: tools.get_upcoming_holidays,
            Intent.VIEW_ANNOUNCEMENTS: tools.get_announcements,
            Intent.UPDATE_SKILLS: tools.get_my_skills,
            Intent.APPROVE_LEAVE: tools.get_pending_leave_requests,
            Intent.REJECT_LEAVE: tools.get_pending_leave_requests,
            Intent.GENERATE_REPORT: tools.get_attendance_overview,
        }.get(intent)
        return getter() if getter else None

    # ---- leave application ----
    @staticmethod
    def _parse_leave(message: str, tools: HRMSTools) -> Optional[Dict[str, Any]]:
        """Leave details written in the message, or None when type or dates are missing."""
        text = message.lower()
        leave_type = next(
            (t for t in tools.leave_types()
             if t.name.lower() in text or t.name.lower().removesuffix(" leave") in text),
            None,
        )
        try:
            days = [date.fromisoformat(d) for d in re.findall(r"\b\d{4}-\d{2}-\d{2}\b", message)]
        except ValueError:
            return None
        if not days:
            if _has(text, "tomorrow"):
                days = [date.today() + timedelta(days=1)]
            elif _has(text, "today"):
                days = [date.today()]
        if leave_type is None or not days:
            return None
        start, end = days[0], days[-1]
        reason = re.search(r"\b(?:because(?: of)?|due to|reason:?)\s+(.+)$", message, re.I)
        if reason is None:  # "... for a wedding", but not the "for" in "apply for leave"
            reason = re.search(r"(?:\d{4}-\d{2}-\d{2}|today|tomorrow)\s+for\s+(.+)$", message, re.I)
        return {
            "leave_type_id": leave_type.id,
            "leave_type_name": leave_type.name,
            "start_date": start.isoformat(),
            "end_date": end.isoformat(),
            "reason": reason.group(1).strip() if reason else "Requested through the AI assistant",
        }

    # ---- replies ----
    def _generate(self, message: str, intent: Intent, role: str, data: Optional[dict]) -> str:
        fallback = self._rule_reply(intent, data)
        if not self.client:
            return fallback
        try:
            response = self.client.chat.completions.create(
                model=settings.OPENAI_MODEL,
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": RESPONSE_GENERATION_PROMPT.format(
                        user_message=message, intent=intent.value, user_role=role,
                        available_data=str(data) if data else "None", context="None")},
                ],
                temperature=0.3,
                max_tokens=500,
            )
            return (response.choices[0].message.content or "").strip() or fallback
        except Exception as exc:
            logger.warning("OpenAI response generation failed: %s", exc)
            return fallback

    @staticmethod
    def _rule_reply(intent: Intent, data: Optional[dict]) -> str:
        if intent in STATIC_REPLIES:
            return STATIC_REPLIES[intent]
        data = data or {}
        if "overview" in data:
            o = data["overview"]
            return (
                f"Today: {o['present_today']} of {o['total_employees']} employees present "
                f"({o['late_today']} late), {o['on_leave_today']} on leave and {o['absent_today']} not checked in or absent."
            )
        if "attendance" in data:
            rows = data["attendance"]
            if not rows:
                return "No attendance records found."
            r = rows[0]
            return (
                f"Your latest attendance record ({r['date']}): check-in {r['check_in'] or '-'}, "
                f"check-out {r['check_out'] or '-'}, {r['working_hours']} hours, status {r['status']}."
            )
        if "leave_balance" in data:
            lines = [
                f"{b['leave_type']}: {b['remaining_days']} of {b['total_days']} days remaining"
                + (f" ({b['pending_days']} pending approval)" if b["pending_days"] else "")
                for b in data["leave_balance"]
            ]
            return "Your leave balance:\n" + "\n".join(lines) if lines else "No leave balance information found."
        if "leave_requests" in data:
            lines = [
                f"{r['leave_type']}: {r['start_date']} to {r['end_date']} ({r['total_days']} day(s)) - {r['status']}"
                for r in data["leave_requests"][:5]
            ]
            return "Your recent leave requests:\n" + "\n".join(lines) if lines else "You have no leave requests."
        if "salary" in data:
            s = data["salary"]
            if not s:
                return "No salary details are recorded for you yet. Please contact HR."
            return (
                f"Your monthly salary: gross ${s['total_earnings']:,.2f}, deductions "
                f"${s['total_deductions']:,.2f}, net ${s['net_salary']:,.2f}."
            )
        if "payroll" in data:
            lines = [
                f"{calendar.month_name[p['month']]} {p['year']}: net ${p['net_salary']:,.2f} - "
                + ("paid, payslip available in Payroll" if p["status"] == "processed" else p["status"])
                for p in data["payroll"]
            ]
            return "Your recent payroll:\n" + "\n".join(lines) if lines else "No payroll records found."
        if "holidays" in data:
            lines = [f"{h['name']}: {h['date']} ({h['holiday_type']})" for h in data["holidays"][:5]]
            return "Upcoming holidays:\n" + "\n".join(lines) if lines else "No upcoming holidays."
        if "announcements" in data:
            lines = [f"{a['title']}: {a['content'][:120]}" for a in data["announcements"][:3]]
            return "Latest announcements:\n" + "\n".join(lines) if lines else "No announcements found."
        if "skills" in data:
            names = ", ".join(s["skill"] for s in data["skills"]) or "none yet"
            return f"Skills on your profile: {names}. You can update them in the CV & Skills section."
        if "employees" in data:
            lines = [
                f"{e['name']} ({e['employee_code']}) - {e['designation']}, {e['department']}"
                for e in data["employees"]
            ]
            return "Found employees:\n" + "\n".join(lines) if lines else "No employees found matching your search."
        if "pending_requests" in data:
            rows = data["pending_requests"]
            lines = [
                f"{r['employee_name']} - {r['leave_type']}, {r['start_date']} to {r['end_date']} ({r['total_days']} day(s))"
                for r in rows[:5]
            ]
            return (
                f"{len(rows)} pending leave request(s):\n" + "\n".join(lines)
                + "\nReview them in the Leave section." if lines else "No pending leave requests."
            )
        return UNKNOWN_REPLY

    # ---- entry point ----
    def process_message(
        self, db: Session, user_message: str, user_role: str, employee_id: Optional[int] = None
    ) -> Dict[str, Any]:
        """Process a user message and generate a response. Never changes HR data itself: actions
        come back as a proposal the user confirms through the normal API."""
        intent = self._detect_intent(user_message, user_role)
        if not has_permission(user_role, intent):
            return self._result(intent, NO_PERMISSION)

        tools = HRMSTools(db, user_role, employee_id)
        if intent == Intent.APPLY_LEAVE:
            return self._apply_leave(user_message, tools)
        try:
            data = self._collect(intent, user_message, tools)
        except LookupError as exc:
            return self._result(intent, str(exc))

        page = (
            intent.value.removeprefix("navigate_")
            if intent.value.startswith("navigate_") else PAGES.get(intent)
        )
        return self._result(
            intent, self._generate(user_message, intent, user_role, data),
            action_type="navigate" if page else None,
            action_data={"page": page} if page else None,
        )

    def _apply_leave(self, message: str, tools: HRMSTools) -> Dict[str, Any]:
        if not tools.employee_id:
            return self._result(
                Intent.APPLY_LEAVE,
                "Your login is not linked to an employee profile. Please contact HR.",
            )
        proposal = self._parse_leave(message, tools)
        if proposal is None:
            return self._result(
                Intent.APPLY_LEAVE,
                "Tell me the leave type and dates, for example: apply for sick leave from "
                f"{date.today().isoformat()} to {date.today().isoformat()} because of fever. "
                "Or use the form in the Leave section.",
                action_type="navigate", action_data={"page": "leave"},
            )
        days = (date.fromisoformat(proposal["end_date"]) - date.fromisoformat(proposal["start_date"])).days + 1
        if days < 1:
            return self._result(Intent.APPLY_LEAVE, "The end date is before the start date. Please check the dates.")
        return self._result(
            Intent.APPLY_LEAVE,
            f"I will submit {proposal['leave_type_name']} from {proposal['start_date']} to "
            f"{proposal['end_date']} ({days} day(s)). Reason: {proposal['reason']}. Please confirm.",
            action_type="apply_leave", action_data=proposal, action_required=True,
        )

    @staticmethod
    def _result(
        intent: Intent, response: str, action_type: Optional[str] = None,
        action_data: Optional[dict] = None, action_required: bool = False,
    ) -> Dict[str, Any]:
        return {
            "response": response, "intent": intent.value, "action_required": action_required,
            "action_type": action_type, "action_data": action_data,
        }
