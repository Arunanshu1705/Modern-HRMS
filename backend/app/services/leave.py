"""Leave balance rules."""
from datetime import date
from typing import Optional

from fastapi import HTTPException, status
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models import Employee, LeaveBalance, LeaveRequest, LeaveStatus, LeaveType


def ensure_balances(db: Session, employee: Employee, year: int) -> list[LeaveBalance]:
    """Balances for the year, creating the missing ones (new hire, new year, new leave type)."""
    balances = {
        b.leave_type_id: b
        for b in db.query(LeaveBalance).filter(
            LeaveBalance.employee_id == employee.id, LeaveBalance.year == year
        )
    }
    types = db.query(LeaveType).filter(LeaveType.is_active.is_(True)).order_by(LeaveType.id).all()
    for leave_type in types:
        if leave_type.id not in balances:
            balance = LeaveBalance(
                employee_id=employee.id, leave_type_id=leave_type.id, year=year,
                total_days=leave_type.days_allowed, used_days=0,
                remaining_days=leave_type.days_allowed,
            )
            db.add(balance)
            balances[leave_type.id] = balance
    db.flush()
    return [balances[t.id] for t in types]


def pending_days(db: Session, employee_id: int, leave_type_id: int, year: int) -> int:
    """Days already requested but not decided yet; they are not available for new requests."""
    total = (
        db.query(func.sum(LeaveRequest.total_days))
        .filter(
            LeaveRequest.employee_id == employee_id,
            LeaveRequest.leave_type_id == leave_type_id,
            LeaveRequest.status == LeaveStatus.PENDING,
            LeaveRequest.start_date >= date(year, 1, 1),
            LeaveRequest.start_date <= date(year, 12, 31),
        )
        .scalar()
    )
    return int(total or 0)


def balance_for(db: Session, request: LeaveRequest) -> Optional[LeaveBalance]:
    """Balance a request draws on, locked so two approvals cannot spend the same days."""
    return (
        db.query(LeaveBalance)
        .filter(
            LeaveBalance.employee_id == request.employee_id,
            LeaveBalance.leave_type_id == request.leave_type_id,
            LeaveBalance.year == request.start_date.year,
        )
        .with_for_update()
        .first()
    )


def find_conflict(db: Session, employee_id: int, start: date, end: date) -> Optional[LeaveRequest]:
    return (
        db.query(LeaveRequest)
        .filter(
            LeaveRequest.employee_id == employee_id,
            LeaveRequest.status.in_([LeaveStatus.PENDING, LeaveStatus.APPROVED]),
            LeaveRequest.start_date <= end,
            LeaveRequest.end_date >= start,
        )
        .first()
    )


def submit_request(
    db: Session, employee: Employee, leave_type_id: int, start: date, end: date, reason: str
) -> LeaveRequest:
    """Validate and store a leave request. The caller commits."""
    def refuse(detail: str, code: int = status.HTTP_400_BAD_REQUEST):
        raise HTTPException(status_code=code, detail=detail)

    leave_type = db.get(LeaveType, leave_type_id)
    if leave_type is None or not leave_type.is_active:
        refuse("Leave type not found", status.HTTP_404_NOT_FOUND)
    if start > end:
        refuse("Start date must be before or equal to end date")
    if start.year != end.year:
        refuse("A request cannot span two calendar years. Submit one request per year.")
    if abs(start.year - date.today().year) > 1:
        refuse("Leave can only be requested for last year, this year or next year")
    # Serialise requests per employee so two at once cannot both pass the checks below.
    db.query(Employee).filter(Employee.id == employee.id).with_for_update().one()
    total_days = (end - start).days + 1
    ensure_balances(db, employee, start.year)
    balance = (
        db.query(LeaveBalance)
        .filter_by(employee_id=employee.id, leave_type_id=leave_type_id, year=start.year)
        .one()
    )
    available = balance.remaining_days - pending_days(db, employee.id, leave_type_id, start.year)
    if available < total_days:
        refuse(f"Insufficient leave balance: {max(available, 0)} day(s) of {leave_type.name} available")
    if find_conflict(db, employee.id, start, end):
        refuse("Conflicting leave request exists for this period")
    request = LeaveRequest(
        employee_id=employee.id, leave_type_id=leave_type_id, start_date=start, end_date=end,
        reason=reason.strip(), total_days=total_days, status=LeaveStatus.PENDING,
    )
    db.add(request)
    db.flush()
    return request


def deduct(db: Session, request: LeaveRequest) -> None:
    """Take an approved request's days out of the balance."""
    ensure_balances(db, request.employee, request.start_date.year)
    balance = balance_for(db, request)
    if balance is None or balance.remaining_days < request.total_days:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="Insufficient leave balance to approve"
        )
    balance.used_days += request.total_days
    balance.remaining_days -= request.total_days


def restore(db: Session, request: LeaveRequest) -> None:
    """Give back the days of a request that is no longer approved."""
    balance = balance_for(db, request)
    if balance is not None:
        balance.used_days = max(balance.used_days - request.total_days, 0)
        balance.remaining_days = balance.total_days - balance.used_days
