from datetime import date, datetime
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session, joinedload

from app.core.dependencies import (
    get_current_admin, get_current_employee, get_current_user, get_or_404,
)
from app.database.database import get_db
from app.models import Employee, LeaveBalance, LeaveRequest, LeaveStatus, LeaveType
from app.schemas.leave import (
    LeaveBalanceResponse, LeaveRequestCreate, LeaveRequestDetail, LeaveRequestResponse,
    LeaveTypeCreate, LeaveTypeResponse, LeaveTypeUpdate,
)
from app.services import leave as svc

router = APIRouter()


def _bad_request(detail: str):
    raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=detail)


# Leave types
@router.post("/types", response_model=LeaveTypeResponse)
def create_leave_type(
    leave_type: LeaveTypeCreate,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_admin),
):
    """Create a new leave type (admin only)."""
    if db.query(LeaveType).filter(
        (LeaveType.code == leave_type.code) | (LeaveType.name == leave_type.name)
    ).first():
        _bad_request("Leave type already exists")
    new_leave_type = LeaveType(**leave_type.model_dump())
    db.add(new_leave_type)
    db.commit()
    db.refresh(new_leave_type)
    return new_leave_type


@router.get("/types", response_model=List[LeaveTypeResponse])
def get_leave_types(
    db: Session = Depends(get_db), current_user: dict = Depends(get_current_user)
):
    """Get all leave types."""
    return db.query(LeaveType).filter(LeaveType.is_active.is_(True)).order_by(LeaveType.id).all()


@router.put("/types/{type_id}", response_model=LeaveTypeResponse)
def update_leave_type(
    type_id: int,
    data: LeaveTypeUpdate,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_admin),
):
    """Change a leave policy; this year's balances follow the new entitlement (admin only)."""
    leave_type = get_or_404(db, LeaveType, type_id, "Leave type")
    changes = {k: v for k, v in data.model_dump(exclude_unset=True).items() if v is not None}
    for field, value in changes.items():
        setattr(leave_type, field, value)
    if "days_allowed" in changes:
        for balance in db.query(LeaveBalance).filter(
            LeaveBalance.leave_type_id == type_id, LeaveBalance.year >= date.today().year
        ):
            # Never below what was already taken, so the balance stays consistent.
            balance.total_days = max(leave_type.days_allowed, balance.used_days)
            balance.remaining_days = balance.total_days - balance.used_days
    db.commit()
    db.refresh(leave_type)
    return leave_type


# Balances
def _balances(db: Session, employee: Employee, year: Optional[int]) -> list:
    year = year or date.today().year
    if abs(year - date.today().year) <= 1:
        balances = svc.ensure_balances(db, employee, year)
        db.commit()
    else:
        balances = db.query(LeaveBalance).filter_by(employee_id=employee.id, year=year).all()
    out = []
    for balance in balances:
        item = LeaveBalanceResponse.model_validate(balance)
        item.leave_type_name = balance.leave_type.name
        item.pending_days = svc.pending_days(db, employee.id, balance.leave_type_id, year)
        out.append(item)
    return out


@router.get("/balance", response_model=List[LeaveBalanceResponse])
def get_my_leave_balance(
    year: Optional[int] = None,
    db: Session = Depends(get_db),
    employee: Employee = Depends(get_current_employee),
):
    """Get current employee's leave balance."""
    return _balances(db, employee, year)


@router.get("/balance/{employee_id}", response_model=List[LeaveBalanceResponse])
def get_employee_leave_balance(
    employee_id: int,
    year: Optional[int] = None,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_admin),
):
    """Get leave balance for a specific employee (admin only)."""
    return _balances(db, get_or_404(db, Employee, employee_id, "Employee"), year)


# Requests
def _detail(request: LeaveRequest) -> LeaveRequestDetail:
    employee = request.employee
    base = LeaveRequestResponse.model_validate(request).model_dump()
    base.update(
        employee_name=f"{employee.first_name} {employee.last_name}",
        leave_type_name=request.leave_type.name,
    )
    return LeaveRequestDetail(
        **base,
        employee_code=employee.employee_code,
        department_name=employee.department.name if employee.department else None,
    )


def _query(db: Session):
    return db.query(LeaveRequest).options(
        joinedload(LeaveRequest.employee).joinedload(Employee.department),
        joinedload(LeaveRequest.leave_type),
    )


def _locked(db: Session, request_id: int) -> LeaveRequest:
    """Load a request under a row lock so it can only be decided once."""
    request = (
        db.query(LeaveRequest).filter(LeaveRequest.id == request_id).with_for_update().first()
    )
    if request is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Leave request not found"
        )
    return request


def _require_pending(request: LeaveRequest) -> None:
    if request.status != LeaveStatus.PENDING:
        _bad_request("Leave request is not pending")


def _saved(db: Session, request: LeaveRequest) -> LeaveRequestDetail:
    db.commit()
    db.refresh(request)
    return _detail(request)


@router.post("/request", response_model=LeaveRequestDetail)
def create_leave_request(
    data: LeaveRequestCreate,
    db: Session = Depends(get_db),
    employee: Employee = Depends(get_current_employee),
):
    """Create a new leave request."""
    request = svc.submit_request(
        db, employee, data.leave_type_id, data.start_date, data.end_date, data.reason
    )
    return _saved(db, request)


@router.get("/history", response_model=List[LeaveRequestDetail])
def get_my_leave_history(
    status_filter: Optional[LeaveStatus] = None,
    db: Session = Depends(get_db),
    employee: Employee = Depends(get_current_employee),
):
    """Get current employee's leave history."""
    return _history(db, employee.id, status_filter)


def _history(db: Session, employee_id: int, status_filter: Optional[LeaveStatus]):
    query = _query(db).filter(LeaveRequest.employee_id == employee_id)
    if status_filter:
        query = query.filter(LeaveRequest.status == status_filter)
    return [_detail(r) for r in query.order_by(LeaveRequest.created_at.desc(), LeaveRequest.id.desc()).limit(100)]


@router.get("/requests", response_model=List[LeaveRequestDetail])
def get_leave_requests(
    status_filter: Optional[LeaveStatus] = None,
    limit: int = Query(200, ge=1, le=1000),
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_admin),
):
    """All leave requests, newest first (admin only)."""
    query = _query(db)
    if status_filter:
        query = query.filter(LeaveRequest.status == status_filter)
    return [_detail(r) for r in query.order_by(LeaveRequest.created_at.desc(), LeaveRequest.id.desc()).limit(limit)]


@router.get("/pending", response_model=List[LeaveRequestDetail])
def get_pending_leave_requests(
    db: Session = Depends(get_db), current_user: dict = Depends(get_current_admin)
):
    """Get all pending leave requests (admin only)."""
    query = _query(db).filter(LeaveRequest.status == LeaveStatus.PENDING)
    return [_detail(r) for r in query.order_by(LeaveRequest.created_at.asc())]


@router.put("/{request_id}/approve", response_model=LeaveRequestDetail)
def approve_leave_request(
    request_id: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_admin),
):
    """Approve a leave request (admin only)."""
    request = _locked(db, request_id)
    _require_pending(request)
    svc.deduct(db, request)
    approver = db.query(Employee).filter(Employee.user_id == current_user["id"]).first()
    request.status = LeaveStatus.APPROVED
    request.approved_by = approver.id if approver else None
    request.approved_date = datetime.utcnow()
    request.rejection_reason = None
    return _saved(db, request)


@router.put("/{request_id}/reject", response_model=LeaveRequestDetail)
def reject_leave_request(
    request_id: int,
    rejection_reason: Optional[str] = Query(None, max_length=500),
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_admin),
):
    """Reject a leave request (admin only)."""
    request = _locked(db, request_id)
    _require_pending(request)
    request.status = LeaveStatus.REJECTED
    request.rejection_reason = rejection_reason
    return _saved(db, request)


@router.put("/{request_id}/reopen", response_model=LeaveRequestDetail)
def reopen_leave_request(
    request_id: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_admin),
):
    """Undo an approval or rejection; approved days go back to the balance (admin only)."""
    request = _locked(db, request_id)
    if request.status == LeaveStatus.APPROVED:
        svc.restore(db, request)
    elif request.status == LeaveStatus.REJECTED:
        if svc.find_conflict(db, request.employee_id, request.start_date, request.end_date):
            _bad_request("Another request now covers this period")
    else:
        _bad_request("Only approved or rejected requests can be reopened")
    request.status = LeaveStatus.PENDING
    request.approved_by = request.approved_date = request.rejection_reason = None
    return _saved(db, request)


@router.put("/{request_id}/cancel", response_model=LeaveRequestDetail)
def cancel_leave_request(
    request_id: int,
    db: Session = Depends(get_db),
    employee: Employee = Depends(get_current_employee),
):
    """Cancel your own pending request, or approved leave that has not started yet."""
    request = _locked(db, request_id)
    if request.employee_id != employee.id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Leave request not found"
        )
    if request.status == LeaveStatus.APPROVED and request.start_date > date.today():
        svc.restore(db, request)
    elif request.status != LeaveStatus.PENDING:
        _bad_request("This request can no longer be cancelled")
    request.status = LeaveStatus.CANCELLED
    return _saved(db, request)


@router.get("/employee/{employee_id}", response_model=List[LeaveRequestDetail])
def get_employee_leave_history(
    employee_id: int,
    status_filter: Optional[LeaveStatus] = None,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_admin),
):
    """Get leave history for a specific employee (admin only)."""
    get_or_404(db, Employee, employee_id, "Employee")
    return _history(db, employee_id, status_filter)
