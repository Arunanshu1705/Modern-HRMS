"""Attendance rules shared by the attendance, payroll, reports and chatbot routes."""
from collections import Counter
from datetime import date, datetime, time, timedelta
from typing import Iterable, Optional

from sqlalchemy.orm import Session

from app.core.config import settings
from app.models import (
    Attendance, AttendanceStatus, Employee, EmployeeStatus, Holiday, LeaveRequest, LeaveStatus,
)

ATTENDED = {"present", "late", "half_day"}


def day_bounds(start: date, end: date) -> tuple[datetime, datetime]:
    """Half-open datetime range covering whole days (keeps the index on attendance.date usable)."""
    return datetime.combine(start, time.min), datetime.combine(end + timedelta(days=1), time.min)


def in_range(start: date, end: date):
    lo, hi = day_bounds(start, end)
    return (Attendance.date >= lo) & (Attendance.date < hi)


def find_record(db: Session, employee_id: int, day: date) -> Optional[Attendance]:
    return (
        db.query(Attendance)
        .filter(Attendance.employee_id == employee_id, in_range(day, day))
        .first()
    )


def status_for(check_in: time) -> AttendanceStatus:
    return AttendanceStatus.LATE if check_in >= settings.LATE_AFTER else AttendanceStatus.PRESENT


def hours_between(check_in: Optional[time], check_out: Optional[time]) -> float:
    if not check_in or not check_out:
        return 0.0
    seconds = (datetime.combine(date.min, check_out) - datetime.combine(date.min, check_in)).total_seconds()
    return round(max(seconds, 0) / 3600, 2)


def holiday_dates(db: Session, start: date, end: date) -> dict[date, Holiday]:
    """Active holidays in the range; recurring ones repeat every year."""
    out: dict[date, Holiday] = {}
    for holiday in db.query(Holiday).filter(Holiday.is_active.is_(True)).all():
        years = range(start.year, end.year + 1) if holiday.is_recurring else [holiday.date.year]
        for year in years:
            try:
                day = holiday.date.replace(year=year)
            except ValueError:  # 29 February in a non-leap year
                continue
            if start <= day <= end:
                out[day] = holiday
    return out


def active_employees(db: Session) -> list[Employee]:
    return (
        db.query(Employee)
        .filter(Employee.is_active.is_(True), Employee.status != EmployeeStatus.INACTIVE)
        .order_by(Employee.first_name, Employee.last_name)
        .all()
    )


def calendars(
    db: Session, employees: Iterable[Employee], start: date, end: date
) -> dict[int, dict[date, tuple[Optional[str], Optional[Attendance]]]]:
    """{employee id: {day: (status, record)}}.

    A past working day with neither a record nor approved leave is "absent". Weekends, days
    before joining, future days and today-without-a-check-in have no status.
    """
    employees = list(employees)
    ids = [e.id for e in employees]
    today = date.today()
    records = {
        (r.employee_id, r.date.date()): r
        for r in db.query(Attendance).filter(Attendance.employee_id.in_(ids), in_range(start, end))
    }
    leave: set[tuple[int, date]] = set()
    for request in db.query(LeaveRequest).filter(
        LeaveRequest.employee_id.in_(ids),
        LeaveRequest.status == LeaveStatus.APPROVED,
        LeaveRequest.start_date <= end,
        LeaveRequest.end_date >= start,
    ):
        day = max(request.start_date, start)
        while day <= min(request.end_date, end):
            leave.add((request.employee_id, day))
            day += timedelta(days=1)
    holidays = holiday_dates(db, start, end)
    days = [start + timedelta(days=i) for i in range((end - start).days + 1)]

    out: dict[int, dict] = {}
    for employee in employees:
        row = {}
        for day in days:
            record = records.get((employee.id, day))
            status = None
            if record is not None:
                status = record.status.value
            elif day in holidays:
                status = "holiday"
            elif day.weekday() >= 5:
                status = None
            elif (employee.id, day) in leave:
                status = "on_leave"
            elif day == today and employee.status == EmployeeStatus.ON_LEAVE:
                status = "on_leave"
            elif employee.join_date <= day < today:
                status = "absent"
            row[day] = (status, record)
        out[employee.id] = row
    return out


def count_statuses(calendar: dict) -> Counter:
    return Counter(status for status, _ in calendar.values() if status)


def attendance_rate(counts: Counter) -> Optional[float]:
    """Attended days as a percentage of days the person was expected at work."""
    attended = sum(counts[s] for s in ATTENDED)
    expected = attended + counts["absent"]
    return round(attended / expected * 100, 1) if expected else None


def missing_check_outs(db: Session, days: int = 30) -> list[Attendance]:
    """Past records HR still has to correct because nobody checked out."""
    today = date.today()
    return (
        db.query(Attendance)
        .join(Employee)
        .filter(
            Employee.is_active.is_(True),
            in_range(today - timedelta(days=days), today - timedelta(days=1)),
            Attendance.check_in.isnot(None),
            Attendance.check_out.is_(None),
        )
        .order_by(Attendance.date.desc())
        .all()
    )


def day_summary(db: Session, day: date) -> dict:
    """Headcounts for one day. Only people with a record are present; leave never counts as absent."""
    employees = active_employees(db)
    cals = calendars(db, employees, day, day)
    statuses = Counter(cals[e.id][day][0] for e in employees)
    worked = [
        record.working_hours
        for e in employees
        if (record := cals[e.id][day][1]) is not None and record.working_hours
    ]
    not_checked_in = statuses[None] if day == date.today() and day.weekday() < 5 else 0
    return {
        "total_employees": len(employees),
        "present_today": sum(statuses[s] for s in ATTENDED),
        "late_today": statuses["late"],
        "on_leave_today": statuses["on_leave"],
        "absent_today": statuses["absent"] + not_checked_in,
        "average_working_hours": round(sum(worked) / len(worked), 2) if worked else 0.0,
    }
