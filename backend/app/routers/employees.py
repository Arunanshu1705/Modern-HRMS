from datetime import date
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func
from sqlalchemy.orm import Session, joinedload

from app.core.dependencies import (
    apply_changes, get_current_admin, get_current_employee, get_or_404,
)
from app.database.database import get_db
from app.models import Department, Employee, EmployeeStatus, Role, User
from app.schemas.employee import (
    EmployeeCreate, EmployeeProfile, EmployeeResponse, EmployeeSelfUpdate, EmployeeUpdate,
)
from app.services.leave import ensure_balances

router = APIRouter()


def _profile(employee: Employee) -> EmployeeProfile:
    profile = EmployeeProfile.model_validate(employee)
    profile.department_name = employee.department.name if employee.department else None
    profile.role_name = employee.role.name if employee.role else None
    if employee.user:
        profile.login_user_id = employee.user.id
        profile.login_id = employee.user.user_id
        profile.login_active = employee.user.is_active
    return profile


def _bad_request(detail: str):
    raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=detail)


def _check_email_free(db: Session, email: str, ignore_id: Optional[int] = None) -> None:
    query = db.query(Employee).filter(func.lower(Employee.email) == email.lower())
    if ignore_id is not None:
        query = query.filter(Employee.id != ignore_id)
    if query.first():
        _bad_request("Email already exists")


def _check_links(db: Session, department_id: Optional[int], role_id: Optional[int]) -> None:
    if department_id is not None:
        get_or_404(db, Department, department_id, "Department")
    if role_id is not None:
        get_or_404(db, Role, role_id, "Role")


@router.post("/", response_model=EmployeeResponse)
def create_employee(
    employee: EmployeeCreate,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_admin),
):
    """Create a new employee with this year's leave balances (admin only)."""
    if db.query(Employee).filter(Employee.employee_code == employee.employee_code).first():
        _bad_request("Employee code already exists")
    _check_email_free(db, employee.email)
    _check_links(db, employee.department_id, employee.role_id)
    if employee.user_id is not None:
        get_or_404(db, User, employee.user_id, "User")
        if db.query(Employee).filter(Employee.user_id == employee.user_id).first():
            _bad_request("User is already linked to an employee")

    new_employee = Employee(**employee.model_dump())
    db.add(new_employee)
    db.flush()
    ensure_balances(db, new_employee, date.today().year)
    db.commit()
    db.refresh(new_employee)
    return new_employee


@router.get("/", response_model=List[EmployeeProfile])
def get_employees(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    department_id: Optional[int] = None,
    status_filter: Optional[EmployeeStatus] = None,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_admin),
):
    """Get all employees (admin only)."""
    query = (
        db.query(Employee)
        .options(joinedload(Employee.department), joinedload(Employee.role), joinedload(Employee.user))
        .filter(Employee.is_active.is_(True))
    )
    if department_id:
        query = query.filter(Employee.department_id == department_id)
    if status_filter:
        query = query.filter(Employee.status == status_filter)
    employees = query.order_by(Employee.first_name, Employee.last_name, Employee.id)
    return [_profile(e) for e in employees.offset(skip).limit(limit)]


@router.get("/me", response_model=EmployeeProfile)
def get_my_profile(employee: Employee = Depends(get_current_employee)):
    """Get current employee's profile."""
    return _profile(employee)


@router.put("/me", response_model=EmployeeProfile)
def update_my_profile(
    data: EmployeeSelfUpdate,
    db: Session = Depends(get_db),
    employee: Employee = Depends(get_current_employee),
):
    """Update the contact details and CV summary of your own profile."""
    apply_changes(employee, data.model_dump(exclude_unset=True))
    db.commit()
    db.refresh(employee)
    return _profile(employee)


@router.get("/search/by-name", response_model=List[EmployeeResponse])
def search_employees_by_name(
    name: str,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_admin),
):
    """Search employees by name (admin only)."""
    full_name = Employee.first_name + " " + Employee.last_name
    return (
        db.query(Employee)
        .filter(Employee.is_active.is_(True), full_name.ilike(f"%{name.strip()}%"))
        .order_by(Employee.first_name)
        .limit(20)
        .all()
    )


@router.get("/{employee_id}", response_model=EmployeeProfile)
def get_employee(
    employee_id: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_admin),
):
    """Get a specific employee (admin only)."""
    return _profile(get_or_404(db, Employee, employee_id, "Employee"))


@router.put("/{employee_id}", response_model=EmployeeResponse)
def update_employee(
    employee_id: int,
    employee_update: EmployeeUpdate,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_admin),
):
    """Update an employee (admin only)."""
    employee = get_or_404(db, Employee, employee_id, "Employee")
    changes = employee_update.model_dump(exclude_unset=True)
    if "email" in changes:
        _check_email_free(db, changes["email"], employee.id)
    _check_links(db, changes.get("department_id"), changes.get("role_id"))

    new_status = changes.get("status")
    if new_status is not None and new_status != employee.status and employee.user:
        if new_status == EmployeeStatus.INACTIVE:
            _refuse_self(employee, current_user)
            employee.user.is_active = False
        elif employee.status == EmployeeStatus.INACTIVE:
            employee.user.is_active = True
    apply_changes(employee, changes)
    db.commit()
    db.refresh(employee)
    return employee


def _refuse_self(employee: Employee, current_user: dict) -> None:
    if employee.user_id == current_user["id"]:
        _bad_request("You cannot deactivate your own account")


@router.delete("/{employee_id}")
def delete_employee(
    employee_id: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_admin),
):
    """Deactivate an employee and block their login (admin only)."""
    employee = get_or_404(db, Employee, employee_id, "Employee")
    _refuse_self(employee, current_user)
    employee.is_active = False
    employee.status = EmployeeStatus.INACTIVE
    if employee.user:
        employee.user.is_active = False
    db.commit()
    return {"message": "Employee deactivated successfully"}
