from datetime import date, datetime, time
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_admin, get_current_employee, get_or_404
from app.database.database import get_db
from app.models import Attendance, AttendanceStatus, Employee
from app.schemas.attendance import (
    AttendanceAnalytics, AttendanceDayUpdate, AttendanceOverview, AttendanceResponse,
    CheckInResponse, CheckOutResponse, DayStatus, EmployeeDay,
)
from app.services import attendance as svc

router = APIRouter()
MAX_RANGE_DAYS = 400


def _bad_request(detail: str):
    raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=detail)


def check_range(start: date, end: date) -> None:
    if start > end:
        _bad_request("Start date must be before or equal to end date")
    if (end - start).days > MAX_RANGE_DAYS:
        _bad_request(f"Date range cannot exceed {MAX_RANGE_DAYS} days")


def _history(db: Session, employee_id: int, start: Optional[date], end: Optional[date]):
    query = db.query(Attendance).filter(Attendance.employee_id == employee_id)
    if start:
        query = query.filter(Attendance.date >= svc.day_bounds(start, start)[0])
    if end:
        query = query.filter(Attendance.date < svc.day_bounds(end, end)[1])
    return query.order_by(Attendance.date.desc()).limit(400).all()


@router.post("/check-in", response_model=CheckInResponse)
def check_in(
    db: Session = Depends(get_db), employee: Employee = Depends(get_current_employee)
):
    """Mark employee check-in."""
    now = datetime.now()
    # Lock the employee row so a double click cannot create two records for the day.
    db.query(Employee).filter(Employee.id == employee.id).with_for_update().one()
    if svc.find_record(db, employee.id, now.date()):
        _bad_request("Already checked in today")
    record = Attendance(
        employee_id=employee.id, date=now, check_in=now.time(), status=svc.status_for(now.time())
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    return CheckInResponse(message="Check-in successful", attendance=record)


@router.post("/check-out", response_model=CheckOutResponse)
def check_out(
    db: Session = Depends(get_db), employee: Employee = Depends(get_current_employee)
):
    """Mark employee check-out."""
    now = datetime.now()
    record = svc.find_record(db, employee.id, now.date())
    if not record or record.check_in is None:
        _bad_request("No check-in record found for today")
    if record.check_out:
        _bad_request("Already checked out today")
    record.check_out = now.time()
    record.working_hours = svc.hours_between(record.check_in, record.check_out)
    db.commit()
    db.refresh(record)
    return CheckOutResponse(
        message="Check-out successful", attendance=record, working_hours=record.working_hours
    )


@router.get("/me", response_model=List[AttendanceResponse])
def get_my_attendance(
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
    db: Session = Depends(get_db),
    employee: Employee = Depends(get_current_employee),
):
    """Get current employee's attendance history."""
    return _history(db, employee.id, start_date, end_date)


@router.get("/me/calendar", response_model=List[DayStatus])
def get_my_calendar(
    start_date: date,
    end_date: date,
    db: Session = Depends(get_db),
    employee: Employee = Depends(get_current_employee),
):
    """Status of every day in the range, including absences, leave and holidays."""
    check_range(start_date, end_date)
    days = svc.calendars(db, [employee], start_date, end_date)[employee.id]
    return [_day(day, state, record) for day, (state, record) in days.items()]


def _day(day: date, state: Optional[str], record: Optional[Attendance]) -> DayStatus:
    return DayStatus(
        date=day, status=state,
        check_in=record.check_in if record else None,
        check_out=record.check_out if record else None,
        working_hours=(record.working_hours or 0.0) if record else 0.0,
    )


@router.get("/overview", response_model=AttendanceOverview)
def get_attendance_overview(
    date_filter: Optional[date] = None,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_admin),
):
    """Get attendance overview (admin only)."""
    return svc.day_summary(db, date_filter or date.today())


@router.get("/day", response_model=List[EmployeeDay])
def get_day(
    date_filter: Optional[date] = None,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_admin),
):
    """Every active employee's attendance on one day (admin only)."""
    day = date_filter or date.today()
    employees = svc.active_employees(db)
    cals = svc.calendars(db, employees, day, day)
    return [_employee_day(e, day, *cals[e.id][day]) for e in employees]


def _employee_day(employee: Employee, day: date, state, record) -> EmployeeDay:
    return EmployeeDay(
        **_day(day, state, record).model_dump(),
        employee_id=employee.id,
        employee_name=f"{employee.first_name} {employee.last_name}",
        employee_code=employee.employee_code,
        department_name=employee.department.name if employee.department else None,
    )


@router.get("/flags", response_model=List[EmployeeDay])
def get_flags(
    db: Session = Depends(get_db), current_user: dict = Depends(get_current_admin)
):
    """Recent records with a missing check-out (admin only)."""
    return [
        _employee_day(r.employee, r.date.date(), r.status.value, r)
        for r in svc.missing_check_outs(db)
    ]


@router.get("/employee/{employee_id}", response_model=List[AttendanceResponse])
def get_employee_attendance(
    employee_id: int,
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_admin),
):
    """Get attendance for a specific employee (admin only)."""
    get_or_404(db, Employee, employee_id, "Employee")
    return _history(db, employee_id, start_date, end_date)


@router.put("/employee/{employee_id}", response_model=AttendanceResponse)
def set_employee_day(
    employee_id: int,
    data: AttendanceDayUpdate,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_admin),
):
    """Create or correct one employee's attendance for a day (admin only)."""
    get_or_404(db, Employee, employee_id, "Employee")
    if data.date > date.today():
        _bad_request("Attendance cannot be recorded for a future date")
    record = svc.find_record(db, employee_id, data.date)
    if record is None:
        record = Attendance(
            employee_id=employee_id, date=datetime.combine(data.date, data.check_in or time(0, 0))
        )
        db.add(record)
    record.check_in = None if data.absent else data.check_in
    record.check_out = None if data.absent else data.check_out
    record.working_hours = svc.hours_between(record.check_in, record.check_out)
    record.status = AttendanceStatus.ABSENT if data.absent else svc.status_for(data.check_in)
    if data.notes is not None:
        record.notes = data.notes
    db.commit()
    db.refresh(record)
    return record


@router.get("/analytics", response_model=List[AttendanceAnalytics])
def get_attendance_analytics(
    start_date: date,
    end_date: date,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_admin),
):
    """Get attendance analytics for all employees (admin only)."""
    check_range(start_date, end_date)
    employees = svc.active_employees(db)
    cals = svc.calendars(db, employees, start_date, end_date)
    analytics = []
    for employee in employees:
        counts = svc.count_statuses(cals[employee.id])
        hours = [r.working_hours for _, r in cals[employee.id].values() if r and r.working_hours]
        attended = sum(counts[s] for s in svc.ATTENDED)
        analytics.append(AttendanceAnalytics(
            employee_id=employee.id,
            employee_name=f"{employee.first_name} {employee.last_name}",
            total_days=attended + counts["absent"] + counts["on_leave"],
            present_days=attended,
            absent_days=counts["absent"],
            late_days=counts["late"],
            on_leave_days=counts["on_leave"],
            average_working_hours=round(sum(hours) / len(hours), 2) if hours else 0,
            attendance_percentage=svc.attendance_rate(counts) or 0,
        ))
    return analytics
