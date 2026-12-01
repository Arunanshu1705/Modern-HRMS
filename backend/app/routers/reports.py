import calendar
from collections import Counter
from datetime import date, timedelta
from typing import List, Literal, Optional

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, ConfigDict, Field
from datetime import datetime
from sqlalchemy.orm import Session, joinedload

from app.core.dependencies import get_current_admin, get_or_404
from app.database.database import get_db
from app.models import (
    Employee, EmployeeProject, EmployeeStatus, LeaveRequest, LeaveStatus, PaymentStatus, Payroll,
    Project, SavedReport, User,
)
from app.routers.attendance import check_range
from app.services import attendance as att

router = APIRouter()


def _name(employee: Employee) -> dict:
    return {
        "employee_id": employee.id,
        "employee_name": f"{employee.first_name} {employee.last_name}",
        "employee_code": employee.employee_code,
        "department": employee.department.name if employee.department else "N/A",
    }


def _percent(part: float, whole: float) -> float:
    return round(part / whole * 100, 2) if whole else 0


def month_range(year: int, month: int) -> tuple[date, date]:
    return date(year, month, 1), date(year, month, calendar.monthrange(year, month)[1])


def last_months(count: int) -> list[tuple[int, int]]:
    """[(year, month)] ending with the current month."""
    today = date.today()
    base = today.year * 12 + today.month - 1
    return [((base - k) // 12, (base - k) % 12 + 1) for k in range(count - 1, -1, -1)]


def _employees(db: Session, department_id: Optional[int]) -> list[Employee]:
    employees = att.active_employees(db)
    if department_id:
        employees = [e for e in employees if e.department_id == department_id]
    return employees


# ---- Overview ----
@router.get("/overview")
def get_overview(
    db: Session = Depends(get_db), current_user: dict = Depends(get_current_admin)
):
    """Everything the HR overview, employee and attendance charts need (admin only)."""
    today = date.today()
    employees = att.active_employees(db)
    total = len(employees)

    headcount = []
    for year, month in last_months(12):
        end = month_range(year, month)[1]
        headcount.append({
            "year": year, "month": month,
            "count": sum(1 for e in employees if e.join_date <= end),
        })

    # Average people per working day, per month, for the last six months.
    months = last_months(6)
    start = date(months[0][0], months[0][1], 1)
    cals = att.calendars(db, employees, start, today)
    monthly = []
    for year, month in months:
        first, last = month_range(year, month)
        counts, working_days = Counter(), 0
        day = first
        while day <= min(last, today):
            states = Counter(cals[e.id][day][0] for e in employees)
            attended = sum(states[s] for s in att.ATTENDED)
            if attended or states["absent"] or states["on_leave"]:
                working_days += 1
                counts.update(
                    present=attended, on_leave=states["on_leave"], absent=states["absent"]
                )
            day += timedelta(days=1)
        divisor = working_days or 1
        expected = counts["present"] + counts["absent"]
        monthly.append({
            "year": year, "month": month,
            "present": round(counts["present"] / divisor),
            "on_leave": round(counts["on_leave"] / divisor),
            "absent": round(counts["absent"] / divisor),
            "rate": round(counts["present"] / expected * 100, 1) if expected else None,
        })

    departments = Counter(e.department.name if e.department else "Unassigned" for e in employees)
    tenure_days = [max((today - e.join_date).days, 0) for e in employees]
    quarter_start = date(today.year, 3 * ((today.month - 1) // 3) + 1, 1)
    open_projects = db.query(Project).filter(
        Project.is_active.is_(True), Project.status != "Completed"
    )
    assigned = (
        db.query(EmployeeProject.employee_id)
        .join(Project)
        .join(Employee, Employee.id == EmployeeProject.employee_id)
        .filter(Project.is_active.is_(True), Project.status != "Completed", Employee.is_active.is_(True))
        .distinct()
        .count()
    )
    return {
        "today": att.day_summary(db, today),
        "new_this_month": sum(1 for e in employees if e.join_date >= today.replace(day=1)),
        "new_this_quarter": sum(1 for e in employees if e.join_date >= quarter_start),
        "average_tenure_years": round(sum(tenure_days) / total / 365.25, 1) if total else 0,
        "headcount": headcount,
        "monthly_attendance": monthly,
        "departments": [{"name": n, "count": c} for n, c in departments.most_common()],
        "projects": {"active": open_projects.count(), "assigned_employees": assigned},
        "attention": {
            "pending_leave": db.query(LeaveRequest).filter_by(status=LeaveStatus.PENDING).count(),
            "missing_check_outs": len(att.missing_check_outs(db)),
            "unpaid_payroll": db.query(Payroll).filter(Payroll.status != PaymentStatus.PROCESSED).count(),
            "pending_accounts": (
                db.query(User)
                .join(Employee, Employee.user_id == User.id)
                .filter(
                    User.is_active.is_(False), Employee.is_active.is_(True),
                    Employee.status != EmployeeStatus.INACTIVE,
                )
                .count()
            ),
        },
    }


# ---- Reports ----
@router.get("/attendance")
def get_attendance_report(
    start_date: date,
    end_date: date,
    department_id: Optional[int] = None,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_admin),
):
    """Generate attendance report (admin only)."""
    check_range(start_date, end_date)
    employees = _employees(db, department_id)
    cals = att.calendars(db, employees, start_date, end_date)
    overall, all_hours, breakdown = Counter(), [], []
    for employee in employees:
        counts = att.count_statuses(cals[employee.id])
        hours = [r.working_hours for _, r in cals[employee.id].values() if r and r.working_hours]
        overall.update(counts)
        all_hours += hours
        breakdown.append({
            **_name(employee),
            "present_days": counts["present"],
            "late_days": counts["late"],
            "half_day_days": counts["half_day"],
            "absent_days": counts["absent"],
            "on_leave_days": counts["on_leave"],
            "total_hours": round(sum(hours), 2),
            "average_hours": round(sum(hours) / len(hours), 2) if hours else 0,
            "attendance_percentage": att.attendance_rate(counts) or 0,
        })
    return {
        "summary": {
            "total_records": sum(overall[s] for s in (*att.ATTENDED, "absent")),
            "present_count": overall["present"],
            "absent_count": overall["absent"],
            "late_count": overall["late"],
            "half_day_count": overall["half_day"],
            "on_leave_count": overall["on_leave"],
            "average_hours": round(sum(all_hours) / len(all_hours), 2) if all_hours else 0,
            "attendance_percentage": att.attendance_rate(overall) or 0,
        },
        "employee_breakdown": breakdown,
    }


@router.get("/leave")
def get_leave_report(
    start_date: date,
    end_date: date,
    department_id: Optional[int] = None,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_admin),
):
    """Leave requests that overlap the period (admin only)."""
    check_range(start_date, end_date)
    query = (
        db.query(LeaveRequest)
        .options(joinedload(LeaveRequest.employee), joinedload(LeaveRequest.leave_type))
        .filter(LeaveRequest.start_date <= end_date, LeaveRequest.end_date >= start_date)
    )
    if department_id:
        query = query.join(
            Employee, Employee.id == LeaveRequest.employee_id
        ).filter(Employee.department_id == department_id)
    requests = query.order_by(LeaveRequest.start_date).all()

    by_status = Counter(r.status for r in requests)
    types: dict[int, dict] = {}
    people: dict[int, dict] = {}
    for r in requests:
        approved = r.status == LeaveStatus.APPROVED
        kind = types.setdefault(r.leave_type_id, {
            "leave_type_name": r.leave_type.name, "total_requests": 0,
            "approved_requests": 0, "total_days": 0,
        })
        person = people.setdefault(r.employee_id, {
            **_name(r.employee), "total_requests": 0, "approved_requests": 0,
            "rejected_requests": 0, "pending_requests": 0, "total_leave_days": 0,
        })
        kind["total_requests"] += 1
        person["total_requests"] += 1
        if approved:
            kind["approved_requests"] += 1
            kind["total_days"] += r.total_days
            person["total_leave_days"] += r.total_days
        if f"{r.status.value}_requests" in person:
            person[f"{r.status.value}_requests"] += 1
    return {
        "summary": {
            "total_requests": len(requests),
            "approved_count": by_status[LeaveStatus.APPROVED],
            "rejected_count": by_status[LeaveStatus.REJECTED],
            "pending_count": by_status[LeaveStatus.PENDING],
            "cancelled_count": by_status[LeaveStatus.CANCELLED],
            "total_leave_days": sum(t["total_days"] for t in types.values()),
            "approval_rate": _percent(by_status[LeaveStatus.APPROVED], len(requests)),
        },
        "leave_type_breakdown": list(types.values()),
        "employee_breakdown": list(people.values()),
        "requests": [
            {
                **_name(r.employee), "leave_type": r.leave_type.name,
                "start_date": r.start_date, "end_date": r.end_date, "total_days": r.total_days,
                "status": r.status.value, "reason": r.reason,
            }
            for r in requests
        ],
    }


@router.get("/employees")
def get_employee_report(
    department_id: Optional[int] = None,
    status_filter: Optional[EmployeeStatus] = None,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_admin),
):
    """Generate employee report (admin only)."""
    query = db.query(Employee).filter(Employee.is_active.is_(True))
    if department_id:
        query = query.filter(Employee.department_id == department_id)
    if status_filter:
        query = query.filter(Employee.status == status_filter)
    employees = query.order_by(Employee.first_name, Employee.last_name).all()

    def status_counts(people):
        counts = Counter(e.status for e in people)
        return {
            "total_employees": len(people),
            "active_employees": counts[EmployeeStatus.ACTIVE],
            "inactive_employees": counts[EmployeeStatus.INACTIVE],
            "on_leave_employees": counts[EmployeeStatus.ON_LEAVE],
        }

    departments: dict[int, list] = {}
    roles: dict[int, list] = {}
    for e in employees:
        departments.setdefault(e.department_id or 0, []).append(e)
        roles.setdefault(e.role_id or 0, []).append(e)
    return {
        "summary": status_counts(employees),
        "department_breakdown": [
            {
                "department_id": ident,
                "department_name": people[0].department.name if people[0].department else "Unassigned",
                **status_counts(people),
            }
            for ident, people in departments.items()
        ],
        "role_breakdown": [
            {
                "role_id": ident,
                "role_name": people[0].role.name if people[0].role else "Unassigned",
                "count": len(people),
            }
            for ident, people in roles.items()
        ],
        "employee_list": [
            {
                "id": e.id,
                "employee_code": e.employee_code,
                "name": f"{e.first_name} {e.last_name}",
                "email": e.email,
                "department": e.department.name if e.department else "N/A",
                "designation": e.designation or "N/A",
                "status": e.status.value,
                "join_date": e.join_date.isoformat() if e.join_date else None,
            }
            for e in employees
        ],
    }


@router.get("/payroll")
def get_payroll_report(
    month: int,
    year: int,
    department_id: Optional[int] = None,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_admin),
):
    """Generate payroll report (admin only)."""
    query = (
        db.query(Payroll)
        .join(Employee, Employee.id == Payroll.employee_id)
        .options(joinedload(Payroll.employee))
        .filter(Payroll.month == month, Payroll.year == year)
    )
    if department_id:
        query = query.filter(Employee.department_id == department_id)
    rows = query.order_by(Employee.first_name).all()
    states = Counter(p.status for p in rows)
    net = sum(p.net_salary for p in rows)
    return {
        "summary": {
            "month": month,
            "year": year,
            "total_records": len(rows),
            "total_basic_salary": round(sum(p.basic_salary for p in rows), 2),
            "total_net_salary": round(net, 2),
            "total_deductions": round(sum(p.total_deductions or 0 for p in rows), 2),
            "average_net_salary": round(net / len(rows), 2) if rows else 0,
            "processed_count": states[PaymentStatus.PROCESSED],
            "pending_count": states[PaymentStatus.PENDING],
            "failed_count": states[PaymentStatus.FAILED],
        },
        "employee_breakdown": [
            {
                **_name(p.employee),
                "basic_salary": p.basic_salary,
                "total_earnings": p.total_earnings,
                "total_deductions": p.total_deductions,
                "net_salary": p.net_salary,
                "status": p.status.value,
                "days_present": p.days_present,
                "days_absent": p.days_absent,
            }
            for p in rows
        ],
    }


# ---- Saved reports ----
class SavedReportCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=200)
    kind: Literal["Workforce", "Attendance", "Payroll", "Leave", "Projects"]
    month: int = Field(..., ge=1, le=12)
    year: int = Field(..., ge=2000, le=2100)


class SavedReportResponse(SavedReportCreate):
    model_config = ConfigDict(from_attributes=True)

    id: int
    kind: str
    created_at: datetime


@router.get("/saved", response_model=List[SavedReportResponse])
def get_saved_reports(
    db: Session = Depends(get_db), current_user: dict = Depends(get_current_admin)
):
    """Reports HR has generated, newest first (admin only)."""
    query = db.query(SavedReport).filter(SavedReport.is_active.is_(True))
    return query.order_by(SavedReport.id.desc()).limit(200).all()


@router.post("/saved", response_model=SavedReportResponse, status_code=status.HTTP_201_CREATED)
def create_saved_report(
    data: SavedReportCreate,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_admin),
):
    """Save a report definition (admin only)."""
    if (data.year, data.month) > (date.today().year, date.today().month):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="Reports cannot cover a future month"
        )
    report = SavedReport(**data.model_dump(), created_by=current_user["id"])
    db.add(report)
    db.commit()
    db.refresh(report)
    return report


@router.delete("/saved/{report_id}")
def delete_saved_report(
    report_id: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_admin),
):
    """Delete a saved report (admin only)."""
    db.delete(get_or_404(db, SavedReport, report_id, "Report"))
    db.commit()
    return {"message": "Report deleted successfully"}


@router.get("/saved/{report_id}/table")
def get_saved_report_table(
    report_id: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_admin),
):
    """Column headers and rows of a saved report, built from current data (admin only)."""
    report = get_or_404(db, SavedReport, report_id, "Report")
    start, end = month_range(report.year, report.month)
    if report.kind == "Attendance":
        end = min(end, date.today())
        data = get_attendance_report(start, end, None, db, current_user)["employee_breakdown"]
        columns = [
            ("Code", "employee_code"), ("Employee", "employee_name"), ("Department", "department"),
            ("Present", "present_days"), ("Late", "late_days"), ("Absent", "absent_days"),
            ("On Leave", "on_leave_days"), ("Total Hours", "total_hours"),
            ("Attendance %", "attendance_percentage"),
        ]
    elif report.kind == "Payroll":
        data = get_payroll_report(report.month, report.year, None, db, current_user)["employee_breakdown"]
        columns = [
            ("Code", "employee_code"), ("Employee", "employee_name"), ("Department", "department"),
            ("Gross", "total_earnings"), ("Deductions", "total_deductions"),
            ("Net Salary", "net_salary"), ("Status", "status"),
        ]
    elif report.kind == "Leave":
        data = get_leave_report(start, end, None, db, current_user)["requests"]
        columns = [
            ("Code", "employee_code"), ("Employee", "employee_name"), ("Leave Type", "leave_type"),
            ("From", "start_date"), ("To", "end_date"), ("Days", "total_days"),
            ("Status", "status"), ("Reason", "reason"),
        ]
    elif report.kind == "Projects":
        data = [
            {
                "name": p.name, "status": p.status, "progress": p.progress, "deadline": p.end_date or "",
                "team": "; ".join(
                    f"{m.employee.first_name} {m.employee.last_name}"
                    for m in p.employee_projects if m.employee.is_active
                ),
            }
            for p in db.query(Project).filter(Project.is_active.is_(True)).order_by(Project.id)
        ]
        columns = [
            ("Project", "name"), ("Status", "status"), ("Progress %", "progress"),
            ("Deadline", "deadline"), ("Team", "team"),
        ]
    else:
        data = [
            e for e in get_employee_report(None, None, db, current_user)["employee_list"]
            if e["join_date"] and e["join_date"] <= end.isoformat()
        ]
        columns = [
            ("Code", "employee_code"), ("Employee", "name"), ("Designation", "designation"),
            ("Department", "department"), ("Status", "status"), ("Email", "email"),
            ("Joined", "join_date"),
        ]
    return {
        "name": report.name,
        "headers": [label for label, _ in columns],
        "rows": [[row[key] for _, key in columns] for row in data],
    }
