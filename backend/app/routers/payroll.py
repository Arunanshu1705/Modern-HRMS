from datetime import datetime
from pathlib import Path
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Response, status
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session, joinedload

from app.core.config import settings
from app.core.dependencies import (
    apply_changes, get_current_admin, get_current_employee, get_current_user, get_or_404,
)
from app.database.database import get_db
from app.models import Employee, PaymentStatus, Payroll, Payslip, SalaryDetail
from app.schemas.payroll import (
    PayrollCreate, PayrollResponse, PayrollRunRequest, PayrollRunResult, PayrollRunStatus,
    PayrollRunSummary, PayrollUpdate, PayslipResponse, SalaryDetailCreate, SalaryDetailResponse,
    SalaryDetailUpdate,
)
from app.services import payroll as svc
from app.services.attendance import active_employees

router = APIRouter()


def _bad_request(detail: str):
    raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=detail)


# ---- Salary details ----
def _latest_salary(db: Session, employee_id: int) -> SalaryDetail:
    salary = (
        db.query(SalaryDetail)
        .filter(SalaryDetail.employee_id == employee_id)
        .order_by(SalaryDetail.effective_date.desc(), SalaryDetail.id.desc())
        .first()
    )
    if salary is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Salary details not found"
        )
    return salary


@router.post("/salary-details", response_model=SalaryDetailResponse)
def create_salary_detail(
    salary_detail: SalaryDetailCreate,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_admin),
):
    """Create salary details for an employee (admin only)."""
    get_or_404(db, Employee, salary_detail.employee_id, "Employee")
    values = salary_detail.model_dump()
    svc.totals(values)
    new_salary_detail = SalaryDetail(**values)
    db.add(new_salary_detail)
    db.commit()
    db.refresh(new_salary_detail)
    return new_salary_detail


@router.get("/salary-details/me", response_model=SalaryDetailResponse)
def get_my_salary_detail(
    db: Session = Depends(get_db), employee: Employee = Depends(get_current_employee)
):
    """Get your own salary structure."""
    return _latest_salary(db, employee.id)


@router.get("/salary-details/{employee_id}", response_model=SalaryDetailResponse)
def get_salary_detail(
    employee_id: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_admin),
):
    """Get salary details for an employee (admin only)."""
    return _latest_salary(db, employee_id)


@router.put("/salary-details/{employee_id}", response_model=SalaryDetailResponse)
def update_salary_detail(
    employee_id: int,
    salary_update: SalaryDetailUpdate,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_admin),
):
    """Update salary details for an employee (admin only)."""
    salary = _latest_salary(db, employee_id)
    changes = {k: v for k, v in salary_update.model_dump(exclude_unset=True).items() if v is not None}
    apply_changes(salary, changes)
    svc.totals({k: getattr(salary, k) for k, _ in svc.EARNINGS + svc.DEDUCTIONS})
    db.commit()
    db.refresh(salary)
    return salary


# ---- Monthly runs ----
def _payroll_response(payroll: Payroll) -> PayrollResponse:
    item = PayrollResponse.model_validate(payroll)
    item.employee_name = f"{payroll.employee.first_name} {payroll.employee.last_name}"
    item.employee_code = payroll.employee.employee_code
    return item


@router.get("/runs", response_model=List[PayrollRunSummary])
def get_payroll_runs(
    db: Session = Depends(get_db), current_user: dict = Depends(get_current_admin)
):
    """Payroll totals per month, newest first (admin only)."""
    groups: dict[tuple, list[Payroll]] = {}
    for payroll in db.query(Payroll):
        groups.setdefault((payroll.year, payroll.month), []).append(payroll)
    out = []
    for (year, month), rows in sorted(groups.items(), reverse=True):
        states = {r.status for r in rows}
        if PaymentStatus.FAILED in states:
            state = PaymentStatus.FAILED
        elif PaymentStatus.PENDING in states:
            state = PaymentStatus.PENDING
        else:
            state = PaymentStatus.PROCESSED
        out.append(PayrollRunSummary(
            month=month, year=year, headcount=len(rows), status=state,
            gross=round(sum(r.total_earnings for r in rows), 2),
            deductions=round(sum(r.total_deductions or 0 for r in rows), 2),
            net=round(sum(r.net_salary for r in rows), 2),
        ))
    return out


def _run_candidates(db: Session, month: int, year: int):
    """(new payrolls, number already processed, names without a salary structure)."""
    done = {
        employee_id for (employee_id,) in
        db.query(Payroll.employee_id).filter(Payroll.month == month, Payroll.year == year)
    }
    created, missing = [], []
    for employee in active_employees(db):
        if employee.id in done or (employee.join_date.year, employee.join_date.month) > (year, month):
            continue
        payroll = svc.build_payroll(db, employee, month, year)
        if payroll is None:
            missing.append(f"{employee.first_name} {employee.last_name}")
        else:
            created.append(payroll)
    return created, len(done), missing


@router.get("/runs/preview", response_model=PayrollRunSummary)
def preview_payroll_run(
    month: int,
    year: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_admin),
):
    """Totals a run would create, without saving anything (admin only)."""
    period = PayrollRunRequest(month=month, year=year)
    rows, _, _ = _run_candidates(db, period.month, period.year)
    return PayrollRunSummary(
        month=month, year=year, headcount=len(rows), status=PaymentStatus.PENDING,
        gross=round(sum(r.total_earnings for r in rows), 2),
        deductions=round(sum(r.total_deductions for r in rows), 2),
        net=round(sum(r.net_salary for r in rows), 2),
    )


@router.post("/runs", response_model=PayrollRunResult)
def run_payroll(
    data: PayrollRunRequest,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_admin),
):
    """Create pending payroll for everyone who has none yet for the month (admin only)."""
    today = datetime.now()
    if (data.year, data.month) > (today.year, today.month):
        _bad_request("Payroll cannot be processed for a future month")
    # Serialise runs: two at once would both see "no payroll yet" and pay everyone twice.
    db.query(Employee.id).order_by(Employee.id).with_for_update().all()
    rows, done, missing = _run_candidates(db, data.month, data.year)
    db.add_all(rows)
    db.commit()
    return PayrollRunResult(
        month=data.month, year=data.year, created=len(rows),
        already_processed=done, missing_salary=missing,
    )


@router.put("/runs/status")
def set_run_status(
    data: PayrollRunStatus,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_admin),
):
    """Set the payment status of a whole month (admin only)."""
    rows = db.query(Payroll).filter(Payroll.month == data.month, Payroll.year == data.year).all()
    if not rows:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Payroll run not found")
    for row in rows:
        _set_status(row, data.status)
    db.commit()
    return {"message": "Payroll status updated", "updated": len(rows)}


def _set_status(payroll: Payroll, new_status: PaymentStatus) -> None:
    if payroll.status != new_status:
        payroll.status = new_status
        payroll.processed_date = (
            datetime.utcnow() if new_status == PaymentStatus.PROCESSED else None
        )


# ---- Individual records ----
@router.post("/", response_model=PayrollResponse)
def create_payroll(
    payroll: PayrollCreate,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_admin),
):
    """Create payroll record; totals are calculated from the components (admin only)."""
    get_or_404(db, Employee, payroll.employee_id, "Employee")
    if db.query(Payroll).filter_by(
        employee_id=payroll.employee_id, month=payroll.month, year=payroll.year
    ).first():
        _bad_request("Payroll already exists for this employee, month, and year")
    values = payroll.model_dump()
    new_payroll = Payroll(**values, **svc.totals(values))
    if new_payroll.status == PaymentStatus.PROCESSED:
        new_payroll.processed_date = datetime.utcnow()
    db.add(new_payroll)
    db.commit()
    db.refresh(new_payroll)
    return _payroll_response(new_payroll)


@router.get("/", response_model=List[PayrollResponse])
def get_all_payroll(
    month: Optional[int] = None,
    year: Optional[int] = None,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_admin),
):
    """Payroll records of all employees (admin only)."""
    query = db.query(Payroll).options(joinedload(Payroll.employee))
    if month:
        query = query.filter(Payroll.month == month)
    if year:
        query = query.filter(Payroll.year == year)
    rows = query.order_by(Payroll.year.desc(), Payroll.month.desc(), Payroll.employee_id)
    return [_payroll_response(p) for p in rows.limit(1000)]


def _employee_payroll(db: Session, employee_id: int, year: Optional[int]):
    query = db.query(Payroll).filter(Payroll.employee_id == employee_id)
    if year:
        query = query.filter(Payroll.year == year)
    rows = query.order_by(Payroll.year.desc(), Payroll.month.desc()).limit(120)
    return [_payroll_response(p) for p in rows]


@router.get("/me", response_model=List[PayrollResponse])
def get_my_payroll(
    year: Optional[int] = None,
    db: Session = Depends(get_db),
    employee: Employee = Depends(get_current_employee),
):
    """Get current employee's payroll history."""
    return _employee_payroll(db, employee.id, year)


@router.get("/{employee_id}", response_model=List[PayrollResponse])
def get_employee_payroll(
    employee_id: int,
    year: Optional[int] = None,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_admin),
):
    """Get payroll history for a specific employee (admin only)."""
    get_or_404(db, Employee, employee_id, "Employee")
    return _employee_payroll(db, employee_id, year)


@router.put("/{payroll_id}", response_model=PayrollResponse)
def update_payroll(
    payroll_id: int,
    payroll_update: PayrollUpdate,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_admin),
):
    """Update payroll record (admin only)."""
    payroll = get_or_404(db, Payroll, payroll_id, "Payroll record")
    if payroll_update.status is not None:
        _set_status(payroll, payroll_update.status)
    if payroll_update.processed_date is not None:
        payroll.processed_date = payroll_update.processed_date
    db.commit()
    db.refresh(payroll)
    return _payroll_response(payroll)


# ---- Payslips ----
@router.get("/{payroll_id}/payslip.pdf")
def payroll_payslip(
    payroll_id: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """Payslip PDF: HR may open any, employees only their own once it is paid."""
    payroll = get_or_404(db, Payroll, payroll_id, "Payroll record")
    if current_user["role"] != "admin":
        if payroll.employee.user_id != current_user["id"]:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Not authorized to access this payslip",
            )
        if payroll.status != PaymentStatus.PROCESSED:
            _bad_request("The payslip is available once the salary has been paid")
    name = svc.payslip_filename(payroll.employee, payroll)
    return Response(
        svc.payslip_pdf(payroll.employee, payroll),
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{name}"'},
    )


@router.post("/payslips/{payroll_id}", response_model=PayslipResponse)
def generate_payslip(
    payroll_id: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_admin),
):
    """Generate payslip PDF; generating again replaces the previous file (admin only)."""
    payroll = get_or_404(db, Payroll, payroll_id, "Payroll record")
    settings.PAYSLIP_DIR.mkdir(parents=True, exist_ok=True)
    path = settings.PAYSLIP_DIR / svc.payslip_filename(payroll.employee, payroll)
    path.write_bytes(svc.payslip_pdf(payroll.employee, payroll))

    payslip = db.query(Payslip).filter(Payslip.payroll_id == payroll_id).first()
    if payslip is None:
        payslip = Payslip(
            payroll_id=payroll_id, employee_id=payroll.employee_id,
            month=payroll.month, year=payroll.year,
        )
        db.add(payslip)
    payslip.file_path = path.name
    payslip.generated_date = datetime.utcnow()
    db.commit()
    db.refresh(payslip)
    return payslip


@router.get("/payslips/{payslip_id}/download")
def download_payslip(
    payslip_id: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """Download a generated payslip PDF."""
    payslip = get_or_404(db, Payslip, payslip_id, "Payslip")
    if current_user["role"] != "admin" and payslip.employee.user_id != current_user["id"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized to access this payslip"
        )
    # Older rows stored "payslips/<name>"; only the name matters.
    path = settings.PAYSLIP_DIR / Path(payslip.file_path or "").name
    if not payslip.file_path or not path.is_file():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Payslip file not found"
        )
    return FileResponse(path, media_type="application/pdf", filename=path.name)


@router.get("/payslips/me", response_model=List[PayslipResponse])
def get_my_payslips(
    year: Optional[int] = None,
    db: Session = Depends(get_db),
    employee: Employee = Depends(get_current_employee),
):
    """Get current employee's payslips."""
    query = db.query(Payslip).filter(Payslip.employee_id == employee.id)
    if year:
        query = query.filter(Payslip.year == year)
    return query.order_by(Payslip.year.desc(), Payslip.month.desc()).limit(120).all()
