from datetime import date, datetime
from typing import Any, Dict, Optional

from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.models import (
    Announcement, Attendance, Employee, EmployeeSkill, LeaveRequest, LeaveStatus, LeaveType,
    Payroll, SalaryDetail,
)
from app.services import attendance as att
from app.services import leave as leave_svc
from app.services.payroll import DEDUCTIONS, EARNINGS, salary_on, totals


class HRMSTools:
    """Read-only HRMS lookups for the chatbot. Every one is limited to the caller's own data or
    checks for the admin role."""

    def __init__(self, db: Session, user_role: str, employee_id: Optional[int] = None):
        self.db = db
        self.user_role = user_role
        self.employee_id = employee_id

    def _employee(self) -> Employee:
        employee = self.db.get(Employee, self.employee_id) if self.employee_id else None
        if employee is None:
            raise LookupError("Your login is not linked to an employee profile. Please contact HR.")
        return employee

    def _require_admin(self) -> None:
        if self.user_role != "admin":
            raise PermissionError("Unauthorized access")

    # ---- own data ----
    def get_my_attendance(self) -> Dict[str, Any]:
        records = (
            self.db.query(Attendance)
            .filter(Attendance.employee_id == self._employee().id)
            .order_by(Attendance.date.desc())
            .limit(10)
        )
        clock = lambda t: t.strftime("%I:%M %p") if t else None  # noqa: E731
        return {"attendance": [
            {
                "date": r.date.date().isoformat(),
                "check_in": clock(r.check_in),
                "check_out": clock(r.check_out),
                "working_hours": r.working_hours or 0,
                "status": r.status.value,
            }
            for r in records
        ]}

    def get_my_leave_balance(self) -> Dict[str, Any]:
        employee, year = self._employee(), date.today().year
        return {"leave_balance": [
            {
                "leave_type": b.leave_type.name,
                "total_days": b.total_days,
                "used_days": b.used_days,
                "remaining_days": b.remaining_days,
                "pending_days": leave_svc.pending_days(self.db, employee.id, b.leave_type_id, year),
            }
            for b in leave_svc.ensure_balances(self.db, employee, year)
        ]}

    def get_my_leave_history(self) -> Dict[str, Any]:
        requests = (
            self.db.query(LeaveRequest)
            .filter(LeaveRequest.employee_id == self._employee().id)
            .order_by(LeaveRequest.id.desc())
            .limit(10)
        )
        return {"leave_requests": [
            {
                "leave_type": r.leave_type.name,
                "start_date": r.start_date.isoformat(),
                "end_date": r.end_date.isoformat(),
                "total_days": r.total_days,
                "status": r.status.value,
            }
            for r in requests
        ]}

    def get_my_salary(self) -> Dict[str, Any]:
        salary: Optional[SalaryDetail] = salary_on(self.db, self._employee().id, date.today())
        if salary is None:
            return {"salary": None}
        parts = {k: getattr(salary, k) or 0.0 for k, _ in EARNINGS + DEDUCTIONS}
        return {"salary": {**parts, **totals(parts)}}

    def get_my_payroll(self) -> Dict[str, Any]:
        rows = (
            self.db.query(Payroll)
            .filter(Payroll.employee_id == self._employee().id)
            .order_by(Payroll.year.desc(), Payroll.month.desc())
            .limit(6)
        )
        return {"payroll": [
            {"month": p.month, "year": p.year, "net_salary": p.net_salary, "status": p.status.value}
            for p in rows
        ]}

    def get_my_skills(self) -> Dict[str, Any]:
        links = self.db.query(EmployeeSkill).filter(EmployeeSkill.employee_id == self._employee().id)
        return {"skills": [
            {"skill": s.skill.name, "proficiency_level": s.proficiency_level} for s in links
        ]}

    def leave_types(self) -> list[LeaveType]:
        return self.db.query(LeaveType).filter(LeaveType.is_active.is_(True)).all()

    # ---- company data ----
    def get_upcoming_holidays(self) -> Dict[str, Any]:
        today = date.today()
        upcoming = att.holiday_dates(self.db, today, today.replace(year=today.year + 1, day=1))
        return {"holidays": [
            {"name": h.name, "date": day.isoformat(), "holiday_type": h.holiday_type}
            for day, h in sorted(upcoming.items())[:10]
        ]}

    def get_announcements(self) -> Dict[str, Any]:
        rows = (
            self.db.query(Announcement)
            .filter(
                Announcement.is_active.is_(True),
                or_(Announcement.expiry_date.is_(None), Announcement.expiry_date > datetime.utcnow()),
            )
            .order_by(Announcement.published_date.desc())
            .limit(5)
        )
        return {"announcements": [
            {"title": a.title, "content": a.content, "published_date": a.published_date.isoformat()}
            for a in rows
        ]}

    # ---- admin only ----
    def search_employees(self, text: str) -> Dict[str, Any]:
        self._require_admin()
        like = f"%{text}%"
        rows = (
            self.db.query(Employee)
            .filter(
                Employee.is_active.is_(True),
                or_(
                    (Employee.first_name + " " + Employee.last_name).ilike(like),
                    Employee.employee_code.ilike(like),
                    Employee.designation.ilike(like),
                ),
            )
            .order_by(Employee.first_name)
            .limit(10)
        )
        return {"employees": [
            {
                "name": f"{e.first_name} {e.last_name}",
                "employee_code": e.employee_code,
                "email": e.email,
                "department": e.department.name if e.department else "N/A",
                "designation": e.designation or "N/A",
                "status": e.status.value,
            }
            for e in rows
        ]}

    def get_pending_leave_requests(self) -> Dict[str, Any]:
        self._require_admin()
        rows = (
            self.db.query(LeaveRequest)
            .filter(LeaveRequest.status == LeaveStatus.PENDING)
            .order_by(LeaveRequest.created_at.asc())
            .limit(20)
        )
        return {"pending_requests": [
            {
                "employee_name": f"{r.employee.first_name} {r.employee.last_name}",
                "leave_type": r.leave_type.name,
                "start_date": r.start_date.isoformat(),
                "end_date": r.end_date.isoformat(),
                "total_days": r.total_days,
            }
            for r in rows
        ]}

    def get_attendance_overview(self) -> Dict[str, Any]:
        self._require_admin()
        return {"overview": att.day_summary(self.db, date.today())}
